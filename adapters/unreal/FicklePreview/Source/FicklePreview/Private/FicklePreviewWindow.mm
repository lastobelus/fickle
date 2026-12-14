#include "FicklePreviewWindow.h"

#include "Mac/CocoaThread.h"

FicklePreviewWindow::FState FicklePreviewWindow::Read(void* NativeHandle)
{
    if (!NativeHandle)
    {
        return {};
    }
    NSWindow* Window = (NSWindow*)NativeHandle;
    return MainThreadReturn<FState>(^{
        const bool bVisible = [Window isVisible] && ![Window isMiniaturized] && ![NSApp isHidden];
        return FState{bVisible, bVisible && [Window isKeyWindow] && [NSApp isActive]};
    });
}

void FicklePreviewWindow::Raise(void* NativeHandle)
{
    NSWindow* Window = (NSWindow*)NativeHandle;
    MainThreadCall(^{
        if ([NSApp isHidden])
        {
            [NSApp unhideWithoutActivation];
        }
        if ([Window isMiniaturized])
        {
            [Window deminiaturize:nil];
        }
        [Window makeKeyAndOrderFront:nil];
        if (![NSApp isActive])
        {
            if (@available(macOS 14.0, *))
            {
                [NSApp activate];
            }
            else
            {
                [NSApp activateIgnoringOtherApps:YES];
            }
        }
    });
}
