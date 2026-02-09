# Enable Stereo Mix - PowerShell Script
# Run this as Administrator to enable Stereo Mix automatically

Write-Host "Checking for Stereo Mix..." -ForegroundColor Cyan

# Find Stereo Mix device
$stereoMix = Get-PnpDevice | Where-Object {$_.FriendlyName -like "*Stereo Mix*"}

if ($stereoMix) {
    Write-Host "Found: $($stereoMix.FriendlyName)" -ForegroundColor Green
    
    if ($stereoMix.Status -eq "Error") {
        Write-Host "Enabling Stereo Mix..." -ForegroundColor Yellow
        Enable-PnpDevice -InstanceId $stereoMix.InstanceId -Confirm:$false
        Write-Host "Stereo Mix enabled successfully!" -ForegroundColor Green
        Write-Host ""
        Write-Host "Next steps:" -ForegroundColor Cyan
        Write-Host "1. Right-click speaker icon -> Sounds -> Recording tab"
        Write-Host "2. Right-click 'Stereo Mix' -> Set as Default Device"
        Write-Host "3. Restart the Screen Translator app"
        Write-Host "4. Start Live Captions and play a video!"
    } else {
        Write-Host "Stereo Mix is already enabled!" -ForegroundColor Green
        Write-Host ""
        Write-Host "Make sure it's set as default:" -ForegroundColor Cyan
        Write-Host "1. Right-click speaker icon -> Sounds -> Recording tab"
        Write-Host "2. Right-click 'Stereo Mix' -> Set as Default Device"
    }
} else {
    Write-Host "Stereo Mix not found on this system." -ForegroundColor Red
    Write-Host ""
    Write-Host "Alternative solutions:" -ForegroundColor Yellow
    Write-Host "1. Update your audio drivers (Realtek, etc.)"
    Write-Host "2. Install VB-Audio Virtual Cable: https://vb-audio.com/Cable/"
    Write-Host "3. Some laptops don't have Stereo Mix - use VB-Cable instead"
}

Write-Host ""
Write-Host "Press any key to exit..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
