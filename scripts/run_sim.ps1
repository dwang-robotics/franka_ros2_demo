# Start the headless Franka + camera simulation with ROS 2 bridge (Isaac Sim 5.1.4 pip install in C:\IsaacLab\.venv).
# Usage: powershell -File scripts\run_sim.ps1 [-Seconds 300]
param([int]$Seconds = 300)
$env:ROS_DISTRO = "jazzy"
$env:RMW_IMPLEMENTATION = "rmw_fastrtps_cpp"
$env:PATH = "$env:PATH;c:/isaaclab/.venv/lib/site-packages/isaacsim/exts/isaacsim.ros2.core/jazzy/lib"
Set-Location C:\IsaacLab
& .venv\Scripts\python.exe "$PSScriptRoot\..\sim\franka_camera_bridge.py" --headless --seconds $Seconds
