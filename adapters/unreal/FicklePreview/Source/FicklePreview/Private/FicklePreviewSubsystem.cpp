#include "FicklePreviewSubsystem.h"

#include "FicklePreviewWindow.h"

#include "Algo/AllOf.h"
#include "Dom/JsonObject.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "GenericPlatform/GenericPlatformHttp.h"
#include "GenericPlatform/GenericWindow.h"
#include "HAL/PlatformProcess.h"
#include "HAL/PlatformTime.h"
#include "HttpModule.h"
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"
#include "Misc/CoreMisc.h"
#include "Modules/ModuleManager.h"
#include "Serialization/JsonSerializer.h"
#include "Widgets/Colors/SColorBlock.h"
#include "Widgets/SWindow.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, FicklePreview)

namespace
{
constexpr TCHAR PreviewsPath[] = TEXT("/v1/previews");
constexpr double HeartbeatInterval = 1.0;
constexpr double PollInterval = 0.2;
constexpr double RetryInterval = 1.0;

bool IsLocalServiceUrl(const FString& Url)
{
    static const TCHAR* const Hosts[] = {
        TEXT("http://127.0.0.1"), TEXT("http://localhost"), TEXT("http://[::1]")
    };
    for (const TCHAR* Host : Hosts)
    {
        if (Url.Equals(Host, ESearchCase::IgnoreCase))
        {
            return true;
        }
        const FString Prefix = FString(Host) + TEXT(":");
        if (Url.StartsWith(Prefix, ESearchCase::IgnoreCase))
        {
            const FString Port = Url.RightChop(Prefix.Len());
            return !Port.IsEmpty() && Port.Len() <= 5
                && Algo::AllOf(Port, [](TCHAR Char) { return Char >= '0' && Char <= '9'; })
                && FCString::Atoi(*Port) > 0 && FCString::Atoi(*Port) <= 65535;
        }
    }
    return false;
}

void Cancel(TSharedPtr<IHttpRequest, ESPMode::ThreadSafe>& Request)
{
    if (Request)
    {
        Request->OnProcessRequestComplete().Unbind();
        Request->CancelRequest();
        Request.Reset();
    }
}

bool IsSuccessful(const FHttpResponsePtr& Response, bool bCompleted)
{
    return bCompleted && Response && EHttpResponseCodes::IsOk(Response->GetResponseCode());
}

bool IsExpired(const FHttpResponsePtr& Response)
{
    if (!Response)
    {
        return false;
    }
    const int32 Status = Response->GetResponseCode();
    return Status == 401 || Status == 403 || Status == 404 || Status == 410;
}

TSharedPtr<FJsonObject> ReadObject(const FHttpResponsePtr& Response)
{
    TSharedPtr<FJsonObject> Object;
    FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Response->GetContentAsString()), Object);
    return Object;
}

void WriteObject(const FHttpRequestPtr& Request, const TSharedRef<FJsonObject>& Object)
{
    FString Body;
    FJsonSerializer::Serialize(Object, TJsonWriterFactory<>::Create(&Body));
    Request->SetHeader(TEXT("Content-Type"), TEXT("application/json; charset=utf-8"));
    Request->SetContentAsString(Body);
}
}

bool UFicklePreviewSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
    return (IsRunningGame() || IsRunningClientOnly()) && !IsRunningDedicatedServer()
        && !IsRunningCommandlet() && Super::ShouldCreateSubsystem(Outer);
}

void UFicklePreviewSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);

    ServiceUrl = FPlatformMisc::GetEnvironmentVariable(TEXT("FICKLE_URL"));
    ServiceUrl.RemoveFromEnd(TEXT("/"));
    ReviewId = FPlatformMisc::GetEnvironmentVariable(TEXT("FICKLE_REVIEW_ID"));
    PreviewId = FPlatformMisc::GetEnvironmentVariable(TEXT("FICKLE_PREVIEW_ID"));
    PreviewToken = FPlatformMisc::GetEnvironmentVariable(TEXT("FICKLE_PREVIEW_TOKEN"));
    if (!IsLocalServiceUrl(ServiceUrl) || ReviewId.IsEmpty() || PreviewId.IsEmpty() || PreviewToken.IsEmpty())
    {
        return;
    }

    TickerHandle = FTSTicker::GetCoreTicker().AddTicker(
        FTickerDelegate::CreateUObject(this, &UFicklePreviewSubsystem::TickPreview), 0.05f);
}

void UFicklePreviewSubsystem::Deinitialize()
{
    if (TickerHandle.IsValid())
    {
        FTSTicker::RemoveTicker(TickerHandle);
        TickerHandle.Reset();
    }
    Cancel(RegistrationRequest);
    ResetSession();
    Super::Deinitialize();
}

void UFicklePreviewSubsystem::SetVisibleChoices(const TArray<FString>& Choices)
{
    check(IsInGameThread());
    VisibleChoices.Reset();
    for (const TCHAR* Candidate : {TEXT("A"), TEXT("B")})
    {
        if (Choices.ContainsByPredicate([Candidate](const FString& Choice)
        {
            return Choice.Equals(Candidate, ESearchCase::CaseSensitive);
        }))
        {
            VisibleChoices.Add(Candidate);
        }
    }
}

bool UFicklePreviewSubsystem::TickPreview(float DeltaTime)
{
    const double Now = FPlatformTime::Seconds();
    if (SessionPath.IsEmpty())
    {
        if (!RegistrationRequest && Now >= NextRegistrationAt)
        {
            Register(Now);
        }
        return true;
    }

    UGameViewportClient* Viewport = GetGameInstance()->GetGameViewportClient();
    UpdateOverlay(Viewport);

    const TSharedPtr<SWindow> Window = Viewport ? Viewport->GetWindow() : nullptr;
    const auto NativeWindow = Window ? Window->GetNativeWindow() : nullptr;
    void* NativeHandle = NativeWindow ? NativeWindow->GetOSWindowHandle() : nullptr;

    if (NativeHandle && !FocusRequestId.IsEmpty()
        && !FocusRequestId.Equals(LastHandledFocusRequestId, ESearchCase::CaseSensitive))
    {
        LastHandledFocusRequestId = FocusRequestId;
        FicklePreviewWindow::Raise(NativeHandle);
        bForcePresentation = true;
    }

    const auto WindowState = FicklePreviewWindow::Read(NativeHandle);
    const TArray<FString> NoVisibleChoices;
    const TArray<FString>& Visible = WindowState.bVisible ? VisibleChoices : NoVisibleChoices;
    if (!PresentationRequest && Now >= RetryPresentationAt
        && (bForcePresentation || Now >= NextHeartbeatAt || WindowState.bForeground != bLastSentForeground
            || Visible != LastSentVisible))
    {
        Report(Now, WindowState.bForeground, Visible);
    }
    if (!StateRequest && !SessionPath.IsEmpty() && Now >= NextPollAt)
    {
        Poll(Now);
    }
    return true;
}

void UFicklePreviewSubsystem::UpdateOverlay(UGameViewportClient* Viewport)
{
    if (Overlay && (!bDimmed || OverlayViewport.Get() != Viewport))
    {
        if (UGameViewportClient* OldViewport = OverlayViewport.Get())
        {
            OldViewport->RemoveViewportWidgetContent(Overlay.ToSharedRef());
        }
        Overlay.Reset();
        OverlayViewport.Reset();
    }
    if (!bDimmed || !Viewport)
    {
        return;
    }
    if (!Overlay)
    {
        Overlay = SNew(SColorBlock)
            .Color(FLinearColor(0.0f, 0.0f, 0.0f, 0.56f))
            .Visibility(EVisibility::HitTestInvisible);
        OverlayViewport = Viewport;
    }
    if (!Overlay->GetParentWidget())
    {
        Viewport->AddViewportWidgetContent(Overlay.ToSharedRef(), MAX_int32);
    }
}

UFicklePreviewSubsystem::FRequest UFicklePreviewSubsystem::NewRequest(
    const TCHAR* Verb, const FString& Path, const FString& Token) const
{
    const FRequest Request = FHttpModule::Get().CreateRequest();
    Request->SetURL(ServiceUrl + Path);
    Request->SetVerb(Verb);
    Request->SetHeader(TEXT("Authorization"), TEXT("Bearer ") + Token);
    Request->SetHeader(TEXT("Accept"), TEXT("application/json"));
    Request->SetDelegateThreadPolicy(EHttpRequestDelegateThreadPolicy::CompleteOnGameThread);
    Request->SetTimeout(2.0f);
    return Request;
}

void UFicklePreviewSubsystem::Register(double Now)
{
    NextRegistrationAt = Now + RetryInterval;
    const FRequest Request = NewRequest(TEXT("POST"), PreviewsPath, PreviewToken);
    const TSharedRef<FJsonObject> Body = MakeShared<FJsonObject>();
    Body->SetStringField(TEXT("reviewId"), ReviewId);
    Body->SetStringField(TEXT("previewId"), PreviewId);
    Body->SetNumberField(TEXT("pid"), FPlatformProcess::GetCurrentProcessId());
    WriteObject(Request, Body);
    Request->OnProcessRequestComplete().BindUObject(this, &UFicklePreviewSubsystem::OnRegistered);
    RegistrationRequest = Request;
    if (!Request->ProcessRequest())
    {
        OnRegistered(Request, nullptr, false);
    }
}

void UFicklePreviewSubsystem::Report(double Now, bool bForeground, const TArray<FString>& Visible)
{
    NextHeartbeatAt = Now + HeartbeatInterval;
    bForcePresentation = false;
    bLastSentForeground = bForeground;
    LastSentVisible = Visible;

    const FRequest Request = NewRequest(TEXT("PUT"), SessionPath + TEXT("/presentation"), SessionToken);
    const TSharedRef<FJsonObject> Body = MakeShared<FJsonObject>();
    Body->SetNumberField(TEXT("seq"), ++Sequence);
    Body->SetBoolField(TEXT("foreground"), bForeground);
    TArray<TSharedPtr<FJsonValue>> Labels;
    for (const FString& Label : Visible)
    {
        Labels.Add(MakeShared<FJsonValueString>(Label));
    }
    Body->SetArrayField(TEXT("visible"), MoveTemp(Labels));
    WriteObject(Request, Body);
    Request->OnProcessRequestComplete().BindUObject(this, &UFicklePreviewSubsystem::OnReported);
    PresentationRequest = Request;
    if (!Request->ProcessRequest())
    {
        OnReported(Request, nullptr, false);
    }
}

void UFicklePreviewSubsystem::Poll(double Now)
{
    NextPollAt = Now + PollInterval;
    const FRequest Request = NewRequest(TEXT("GET"), SessionPath + TEXT("/state"), SessionToken);
    Request->SetHeader(TEXT("Cache-Control"), TEXT("no-cache"));
    Request->OnProcessRequestComplete().BindUObject(this, &UFicklePreviewSubsystem::OnPolled);
    StateRequest = Request;
    if (!Request->ProcessRequest())
    {
        OnPolled(Request, nullptr, false);
    }
}

void UFicklePreviewSubsystem::OnRegistered(FRequest Request, FResponse Response, bool bCompleted)
{
    if (Request != RegistrationRequest)
    {
        return;
    }
    RegistrationRequest.Reset();
    if (!IsSuccessful(Response, bCompleted))
    {
        return;
    }
    const TSharedPtr<FJsonObject> Object = ReadObject(Response);
    FString SessionId;
    FString Token;
    if (Object && Object->TryGetStringField(TEXT("sessionId"), SessionId) && !SessionId.IsEmpty()
        && Object->TryGetStringField(TEXT("sessionToken"), Token) && !Token.IsEmpty())
    {
        SessionPath = FString(PreviewsPath) + TEXT("/") + FGenericPlatformHttp::UrlEncode(SessionId);
        SessionToken = MoveTemp(Token);
    }
}

void UFicklePreviewSubsystem::OnReported(FRequest Request, FResponse Response, bool bCompleted)
{
    if (Request != PresentationRequest)
    {
        return;
    }
    PresentationRequest.Reset();
    if (IsExpired(Response))
    {
        ResetSession();
    }
    else if (!IsSuccessful(Response, bCompleted))
    {
        bForcePresentation = true;
        RetryPresentationAt = FPlatformTime::Seconds() + RetryInterval;
    }
}

void UFicklePreviewSubsystem::OnPolled(FRequest Request, FResponse Response, bool bCompleted)
{
    if (Request != StateRequest)
    {
        return;
    }
    StateRequest.Reset();
    if (IsExpired(Response))
    {
        ResetSession();
        return;
    }
    if (!IsSuccessful(Response, bCompleted))
    {
        NextPollAt = FPlatformTime::Seconds() + RetryInterval;
        return;
    }

    const TSharedPtr<FJsonObject> Object = ReadObject(Response);
    bool bShouldDim = false;
    if (!Object || !Object->TryGetBoolField(TEXT("dimmed"), bShouldDim))
    {
        return;
    }
    bDimmed = bShouldDim;
    FocusRequestId.Reset();
    const TSharedPtr<FJsonValue> Focus = Object->TryGetField(TEXT("focusRequestId"));
    if (Focus && Focus->Type == EJson::String)
    {
        Focus->TryGetString(FocusRequestId);
    }
}

void UFicklePreviewSubsystem::ResetSession()
{
    Cancel(PresentationRequest);
    Cancel(StateRequest);
    SessionPath.Reset();
    SessionToken.Reset();
    Sequence = 0;
    bForcePresentation = true;
    RetryPresentationAt = 0;
    NextPollAt = 0;
    FocusRequestId.Reset();
    bDimmed = false;
    UpdateOverlay(nullptr);
}
