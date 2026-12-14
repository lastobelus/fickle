#pragma once

#include "Containers/Ticker.h"
#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "FicklePreviewSubsystem.generated.h"

class IHttpRequest;
class IHttpResponse;
class SWidget;
class UGameViewportClient;

UCLASS()
class FICKLEPREVIEW_API UFicklePreviewSubsystem : public UGameInstanceSubsystem
{
    GENERATED_BODY()

public:
    virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;

    // Call after changing what the game displays. Pass A, B, both, or neither.
    UFUNCTION(BlueprintCallable, Category = "Fickle Preview")
    void SetVisibleChoices(const TArray<FString>& Choices);

private:
    using FRequest = TSharedPtr<IHttpRequest, ESPMode::ThreadSafe>;
    using FResponse = TSharedPtr<IHttpResponse, ESPMode::ThreadSafe>;

    bool TickPreview(float DeltaTime);
    void UpdateOverlay(UGameViewportClient* Viewport);
    FRequest NewRequest(const TCHAR* Verb, const FString& Path, const FString& Token) const;
    void Register(double Now);
    void Report(double Now, bool bForeground, const TArray<FString>& Visible);
    void Poll(double Now);
    void OnRegistered(FRequest Request, FResponse Response, bool bCompleted);
    void OnReported(FRequest Request, FResponse Response, bool bCompleted);
    void OnPolled(FRequest Request, FResponse Response, bool bCompleted);
    void ResetSession();

    FString ServiceUrl;
    FString ReviewId;
    FString PreviewId;
    FString PreviewToken;
    FString SessionPath;
    FString SessionToken;

    FTSTicker::FDelegateHandle TickerHandle;
    FRequest RegistrationRequest;
    FRequest PresentationRequest;
    FRequest StateRequest;
    double NextRegistrationAt = 0;
    double NextHeartbeatAt = 0;
    double RetryPresentationAt = 0;
    double NextPollAt = 0;
    int64 Sequence = 0;

    TArray<FString> VisibleChoices;
    TArray<FString> LastSentVisible;
    bool bLastSentForeground = false;
    bool bForcePresentation = true;
    FString FocusRequestId;
    FString LastHandledFocusRequestId;

    TWeakObjectPtr<UGameViewportClient> OverlayViewport;
    TSharedPtr<SWidget> Overlay;
    bool bDimmed = false;
};
