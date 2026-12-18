"""Franka in Isaac Sim, connected to ROS 2.

Publishes   /joint_states      (sensor_msgs/JointState, the arm's measured joint angles)
            /clock
            /camera/image_raw  (sensor_msgs/Image, 640x480 rgb8, camera at /World/Camera)
Subscribes  /joint_command     (sensor_msgs/JointState, target joint angles by name)

Easiest launch: powershell -File scripts\\run_sim.ps1 -Seconds 300
That script sets ROS_DISTRO, RMW_IMPLEMENTATION and PATH, then runs this file
(add --headless to run without a window). Start the nodes afterwards, see README.md.
"""
import argparse
import time

parser = argparse.ArgumentParser()
parser.add_argument("--headless", action="store_true")
parser.add_argument("--seconds", type=float, default=0, help="stop after this long (0 = until the window is closed)")
args = parser.parse_args()


def log(msg):
    print(f"FRANKA_BRIDGE {time.strftime('%H:%M:%S')}: {msg}", flush=True)


from isaacsim import SimulationApp

app = SimulationApp({"headless": args.headless})

import isaacsim.core.experimental.utils.app as app_utils
import omni.graph.core as og
import omni.usd
from isaacsim.core.simulation_manager import SimulationManager
from isaacsim.storage.native import get_assets_root_path
from pxr import Gf, Sdf, UsdGeom, UsdLux, UsdPhysics

app_utils.enable_extension("isaacsim.ros2.bridge")
app.update()

root = get_assets_root_path()
if root is None:
    raise SystemExit("could not find the Isaac Sim assets folder")
ctx = omni.usd.get_context()
ctx.new_stage()
app.update()
stage = ctx.get_stage()
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
UsdGeom.SetStageMetersPerUnit(stage, 1.0)
UsdPhysics.Scene.Define(stage, "/World/PhysicsScene").CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1))
UsdLux.DomeLight.Define(stage, "/World/Light").CreateIntensityAttr(1000)
ground = UsdGeom.Cube.Define(stage, "/World/Ground")
ground.CreateSizeAttr(1.0)
UsdGeom.XformCommonAPI(ground).SetScale(Gf.Vec3f(4, 4, 0.02))
UsdGeom.XformCommonAPI(ground).SetTranslate(Gf.Vec3d(0, 0, -0.01))
UsdPhysics.CollisionAPI.Apply(ground.GetPrim())

robot = stage.DefinePrim("/World/Franka", "Xform")
robot.GetReferences().AddReference(root + "/Isaac/Robots/FrankaRobotics/FrankaPanda/franka.usd")
log("loading Franka")
from isaacsim.core.experimental.utils.stage import is_stage_loading

app.update()
while is_stage_loading():
    app.update()

keys = og.Controller.Keys
og.Controller.edit(
    {"graph_path": "/World/ROS2_Franka", "evaluator_name": "execution"},
    {
        keys.CREATE_NODES: [
            ("Tick", "omni.graph.action.OnPlaybackTick"),
            ("SimTime", "isaacsim.core.nodes.IsaacReadSimulationTime"),
            ("PubClock", "isaacsim.ros2.bridge.ROS2PublishClock"),
            ("PubJoints", "isaacsim.ros2.bridge.ROS2PublishJointState"),
            ("SubJoints", "isaacsim.ros2.bridge.ROS2SubscribeJointState"),
            ("Controller", "isaacsim.core.nodes.IsaacArticulationController"),
        ],
        keys.SET_VALUES: [
            ("PubJoints.inputs:targetPrim", [Sdf.Path("/World/Franka")]),
            ("PubJoints.inputs:topicName", "joint_states"),
            ("SubJoints.inputs:topicName", "joint_command"),
            ("Controller.inputs:robotPath", "/World/Franka"),
        ],
        keys.CONNECT: [
            ("Tick.outputs:tick", "PubClock.inputs:execIn"),
            ("Tick.outputs:tick", "PubJoints.inputs:execIn"),
            ("Tick.outputs:tick", "SubJoints.inputs:execIn"),
            ("Tick.outputs:tick", "Controller.inputs:execIn"),
            ("SimTime.outputs:simulationTime", "PubClock.inputs:timeStamp"),
            ("SimTime.outputs:simulationTime", "PubJoints.inputs:timeStamp"),
            ("SubJoints.outputs:jointNames", "Controller.inputs:jointNames"),
            ("SubJoints.outputs:positionCommand", "Controller.inputs:positionCommand"),
            ("SubJoints.outputs:velocityCommand", "Controller.inputs:velocityCommand"),
            ("SubJoints.outputs:effortCommand", "Controller.inputs:effortCommand"),
        ],
    },
)
# --- camera: looks at the arm from the front, published as sensor_msgs/Image on /camera/image_raw
cam = UsdGeom.Camera.Define(stage, "/World/Camera")
cam.CreateFocalLengthAttr(18.0)
view = Gf.Matrix4d().SetLookAt(Gf.Vec3d(1.7, 0.0, 0.8), Gf.Vec3d(0.0, 0.0, 0.4), Gf.Vec3d(0, 0, 1))
cam_xf = UsdGeom.Xformable(cam.GetPrim())
cam_xf.AddTransformOp().Set(view.GetInverse())
app.update()

og.Controller.edit(
    {"graph_path": "/World/ROS2_Camera", "evaluator_name": "execution"},
    {
        keys.CREATE_NODES: [
            ("Tick", "omni.graph.action.OnPlaybackTick"),
            ("RenderProduct", "isaacsim.core.nodes.IsaacCreateRenderProduct"),
            ("CamRGB", "isaacsim.ros2.bridge.ROS2CameraHelper"),
        ],
        keys.SET_VALUES: [
            ("RenderProduct.inputs:cameraPrim", [Sdf.Path("/World/Camera")]),
            ("RenderProduct.inputs:width", 640),
            ("RenderProduct.inputs:height", 480),
            ("CamRGB.inputs:type", "rgb"),
            ("CamRGB.inputs:topicName", "camera/image_raw"),
            ("CamRGB.inputs:frameId", "camera"),
        ],
        keys.CONNECT: [
            ("Tick.outputs:tick", "RenderProduct.inputs:execIn"),
            ("RenderProduct.outputs:execOut", "CamRGB.inputs:execIn"),
            ("RenderProduct.outputs:renderProductPath", "CamRGB.inputs:renderProductPath"),
        ],
    },
)

SimulationManager.setup_simulation(dt=1.0 / 60.0, device="cpu")
app.update()
app_utils.play()
log("playing: publishing /joint_states, /clock and /camera/image_raw, listening on /joint_command")

t_end = time.time() + args.seconds if args.seconds else float("inf")
n = 0
while app.is_running() and time.time() < t_end:
    app.update()
    n += 1
    if n % 600 == 0:
        log(f"{n} frames")
app_utils.stop()
log(f"done, {n} frames")
app.close()
