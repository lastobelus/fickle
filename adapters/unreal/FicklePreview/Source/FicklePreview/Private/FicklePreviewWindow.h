#pragma once

namespace FicklePreviewWindow
{
struct FState
{
    bool bVisible = false;
    bool bForeground = false;
};

FState Read(void* NativeHandle);
void Raise(void* NativeHandle);
}
