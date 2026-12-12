import pybullet as p
import time
import math
import pybullet_data

HOME = [0, -math.pi/4, 0, -3*math.pi/4, 0, math.pi/2, math.pi/4]
DOWN = p.getQuaternionFromEuler([math.pi, 0, 0])
OPEN_CLAW = 0.04

physicsClient = p.connect(p.GUI)
p.setAdditionalSearchPath(pybullet_data.getDataPath()) #optionally
p.setGravity(0,0,-9.81)
planeId = p.loadURDF("plane.urdf")

p.resetDebugVisualizerCamera(
    cameraDistance=1.5,                  # zoom: más pequeño = más cerca
    cameraYaw=50,                        # giro horizontal, en grados
    cameraPitch=-35,                     # inclinación: -90 = desde arriba
    cameraTargetPosition=[0.3, 0.3, 0],  # punto al que mira
)

startPos = [0,0,0]
startOrientation = p.getQuaternionFromEuler([0,0,0])

# Load franka panda
pandaId = p.loadURDF("franka_panda/panda.urdf", startPos, startOrientation, useFixedBase=True)
#p.resetBasePositionAndOrientation(pandaId, startPos, startOrientation)

cubeId = p.loadURDF("cube_small.urdf", [0.6, -0.2, 0.025], [0,0,0,1])
trayId = p.loadURDF("tray/traybox.urdf", [0, 0.65, 0], [0,0,0,1])
trayPos, _ = p.getBasePositionAndOrientation(trayId)
trayX, trayY, trayZ = trayPos

def simulate(steps):
    for i in range(1,steps+1):
        p.stepSimulation()
        time.sleep(1./240.)

def move_to(pos):
    angles = p.calculateInverseKinematics(
        pandaId, 11, pos, DOWN,
        maxNumIterations=500, residualThreshold=1e-5,
    )
    for i in range(0,7):
        p.setJointMotorControl2(
            pandaId, i, p.POSITION_CONTROL,
            targetPosition=angles[i],
            maxVelocity=1)
    simulate(240)

def rest_arm():
    # Lets put the robotic arm in rest position
    for i in range(0,7):
        p.setJointMotorControl2(pandaId, i, p.POSITION_CONTROL, targetPosition=HOME[i])
    simulate(240)
    for i in range(9,11):
        p.setJointMotorControl2(
            pandaId, i, p.POSITION_CONTROL,
            targetPosition=0,
            maxVelocity=1,
            force=50)
    simulate(240)

def set_claw(opening):
    states = [0, OPEN_CLAW]
    for i in range(9,11):
        p.setJointMotorControl2(
            pandaId, i, p.POSITION_CONTROL,
            targetPosition=states[int(opening)],
            maxVelocity=1,
            force=50)
    simulate(240)

def check_claw(pos) -> bool:
    clawPos = p.getLinkState(pandaId, 11)[4]
    for (a, b) in zip(clawPos, pos):
        if not math.isclose(a,b,abs_tol=0.01):
            return False
    return True

def wait_claw(pos):
    count = 0
    while not check_claw(pos) and count<50: 
            simulate(40)
            count += 1

def pick_and_place(target, position):
    (x,y,z), orn = p.getBasePositionAndOrientation(target)
    # Move 1
    move_to([x,y,z+0.275])
    # Open Claw 1
    set_claw(True)
    # Move 2
    move_to([x,y,z])
    wait_claw([x,y,z])
    # Close Claw
    set_claw(False)
    # Move 3
    move_to([x,y,z+0.275])
    # Move 4
    move_to(position)
    wait_claw(position)
    # Open Claw 2
    set_claw(True)

    rest_arm()
    
    (x,y,z), orn = p.getBasePositionAndOrientation(target)
    x_p,y_p,z_p = position
    return ((x_p-0.3) <= x <= (x_p+0.3)
            and (y_p-0.3) <= y <= (y_p+0.3)
            and math.isclose(z, 0.04, abs_tol=0.01))


rest_arm()
pandaJointPos = p.getJointState(pandaId, 1)[0]
clawPos = p.getLinkState(pandaId, 11)[4]
print(f"Joint 1: {pandaJointPos}")
print(f"Claw pos: {clawPos}")


result = pick_and_place(cubeId, [trayX, trayY, trayZ+0.3])
print(result)

while p.isConnected():
    p.stepSimulation()
    time.sleep(1./240.)