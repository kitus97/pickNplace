import math
import random
import time

import pybullet as p
import pybullet_data

from src.simulator import Detection, next_piece

# ---------- Settings ----------
NUM_CUBES = 10
SEED = 42
TIME_STEP = 1./240.

RED = [1, 0, 0, 1]
BLUE = [0, 0, 1, 1]

# Panda joints and links
ARM_JOINTS = range(0, 7)
FINGER_JOINTS = range(9, 11)
CLAW_LINK = 11

HOME = [0, -math.pi/4, 0, -3*math.pi/4, 0, math.pi/2, math.pi/4]
DOWN = p.getQuaternionFromEuler([math.pi, 0, 0])
OPEN_CLAW = 0.04
ARM_SPEED = 2

# Heights
CUBE_Z = 0.025          # cube resting on the floor
CUBE_IN_TRAY_Z = 0.04   # cube resting on the tray
LIFT = 0.275            # how far above the cube the claw moves
DROP_Z = 0.3            # height to release the cube over the tray

TRAY_BLUE = [0, 0.65, 0]
TRAY_RED = [0, -0.65, 0]

rng = random.Random(SEED)


# ---------- Scene ----------
p.connect(p.GUI)
p.setAdditionalSearchPath(pybullet_data.getDataPath())
p.setGravity(0, 0, -9.81)
p.resetDebugVisualizerCamera(
    cameraDistance=1.5,                  # zoom: smaller = closer
    cameraYaw=50,                        # horizontal rotation, in degrees
    cameraPitch=-35,                     # tilt: -90 = from above
    cameraTargetPosition=[0.3, 0.3, 0],  # point to look at
)

p.loadURDF("plane.urdf")
pandaId = p.loadURDF("franka_panda/panda.urdf", [0, 0, 0], useFixedBase=True)

# Random cube positions, at least 12 cm apart
cubePositions = []
while len(cubePositions) < NUM_CUBES:
    x = rng.uniform(0.3, 0.65)
    y = rng.uniform(-0.25, 0.25)
    close = [pos for pos in cubePositions if math.dist((x, y), pos) < 0.12]
    if not close:
        cubePositions.append((x, y))

cubeColors = {}  # cube id -> color
for i, (x, y) in enumerate(cubePositions):
    cubeId = p.loadURDF("cube_small.urdf", [x, y, CUBE_Z])
    color = RED if i % 2 else BLUE
    p.changeVisualShape(cubeId, -1, rgbaColor=color)
    cubeColors[cubeId] = color

p.loadURDF("tray/traybox.urdf", TRAY_BLUE)
p.loadURDF("tray/traybox.urdf", TRAY_RED)


# ---------- Robot ----------
def simulate(steps):
    for _ in range(steps):
        p.stepSimulation()
        time.sleep(TIME_STEP)

def get_claw_pos():
    return p.getLinkState(pandaId, CLAW_LINK)[4]

def move_to(pos):
    angles = p.calculateInverseKinematics(
        pandaId, CLAW_LINK, pos, DOWN,
        maxNumIterations=500, residualThreshold=1e-5,
    )
    for i in ARM_JOINTS:
        p.setJointMotorControl2(
            pandaId, i, p.POSITION_CONTROL,
            targetPosition=angles[i],
            maxVelocity=ARM_SPEED)
    simulate(240)

def set_claw(opening):
    for i in FINGER_JOINTS:
        p.setJointMotorControl2(
            pandaId, i, p.POSITION_CONTROL,
            targetPosition=OPEN_CLAW if opening else 0,
            maxVelocity=1,
            force=50)
    simulate(240)

def rest_arm():
    # Lets put the robotic arm in rest position
    for i in ARM_JOINTS:
        p.setJointMotorControl2(pandaId, i, p.POSITION_CONTROL, targetPosition=HOME[i])
    simulate(240)
    set_claw(False)

def check_claw(pos) -> bool:
    for (a, b) in zip(get_claw_pos(), pos):
        if not math.isclose(a, b, abs_tol=0.01):
            return False
    return True

def wait_claw(pos):
    count = 0
    while not check_claw(pos) and count < 50:
        simulate(40)
        count += 1


# ---------- Pick and place ----------
def pick_and_place(target, position) -> bool:
    (x, y, z), _ = p.getBasePositionAndOrientation(target)

    # Pick
    move_to([x, y, z+LIFT])
    set_claw(True)
    move_to([x, y, z])
    wait_claw([x, y, z])
    set_claw(False)
    move_to([x, y, z+LIFT])

    # Place
    move_to(position)
    wait_claw(position)
    set_claw(True)
    rest_arm()

    # Check where the cube really ended up
    (x, y, z), _ = p.getBasePositionAndOrientation(target)
    x_p, y_p, _ = position
    return ((x_p-0.3) <= x <= (x_p+0.3)
            and (y_p-0.3) <= y <= (y_p+0.3)
            and math.isclose(z, CUBE_IN_TRAY_Z, abs_tol=0.01))

def get_detections(resolved) -> list:
    detections = []
    for cubeId in cubeColors:
        (x, y, _), _ = p.getBasePositionAndOrientation(cubeId)
        detections.append(Detection(
            id=cubeId,
            coord_x=x,
            coord_y=y,
            confidence=1.0,
            resolved=cubeId in resolved
        ))
    return detections

def grid_points(n, x_range, y_range) -> list:
    if n == 0:
        return []
    cols = math.ceil(math.sqrt(n))
    rows = math.ceil(n / cols)
    cell_w = (x_range[1] - x_range[0]) / cols
    cell_h = (y_range[1] - y_range[0]) / rows
    points = []
    for i in range(n):
        row, col = divmod(i, cols)
        points.append((x_range[0] + (col + 0.5) * cell_w,
                       y_range[0] + (row + 0.5) * cell_h))
    return points


# ---------- Main ----------
# One cell per cube in each tray. The y range is off-center because
# the arm barely reaches the far side of the tray.
numRed = sum(color == RED for color in cubeColors.values())
numBlue = NUM_CUBES - numRed
redCells = grid_points(numRed, (TRAY_RED[0]-0.15, TRAY_RED[0]+0.15), (TRAY_RED[1]-0.08, TRAY_RED[1]+0.15))
blueCells = grid_points(numBlue, (TRAY_BLUE[0]-0.15, TRAY_BLUE[0]+0.15), (TRAY_BLUE[1]-0.15, TRAY_BLUE[1]+0.08))

rest_arm()

resolved = set()
corrects = 0
while True:
    clawX, clawY, _ = get_claw_pos()
    nextId = next_piece((clawX, clawY), get_detections(resolved))
    if nextId is None:
        break
    cells = redCells if cubeColors[nextId] == RED else blueCells
    x, y = cells.pop(0)
    corrects += int(pick_and_place(nextId, [x, y, DROP_Z]))
    resolved.add(nextId)

print(f"Score: {corrects}/{NUM_CUBES}")

# Keep the window open
while p.isConnected():
    p.stepSimulation()
    time.sleep(TIME_STEP)
