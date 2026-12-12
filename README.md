# Pick and place with a Franka Panda

**English** · [Català](README.ca.md)

A robot arm simulated in [PyBullet](https://pybullet.org) picks up cubes of two colors and drops each color in its own tray. No hardware needed.

[![Demo: the arm sorts six cubes into two trays](docs/demo.png)](docs/demo.mp4)

*Click the image to watch the video (30 s, 2× speed): 6 cubes, `SEED = 42`, `ARM_SPEED = 2`.*

## Running it

You need [uv](https://docs.astral.sh/uv/) and Python 3.12 or later.

```bash
uv sync
uv run main.py
```

To run the tests for the piece selection:

```bash
uv run python -m unittest tests.test_pieces
```

The settings are at the top of `main.py`: number of cubes (`NUM_CUBES`), random seed (`SEED`) and arm speed in rad/s (`ARM_SPEED`).

## How it works

1. **Scene.** Cubes appear at random positions, at least 12 cm apart. The same seed always gives the same scene.
2. **Detection.** `get_detections` reads the position of each cube from the simulator and flags the ones already handled.
3. **Selection.** `next_piece` discards pieces that are already handled, have a confidence below 0.8 or lie outside the work area. From the rest, it picks the one closest to the gripper; ties go to the lowest id.
4. **Motion.** Inverse kinematics gives the joint angles that bring the gripper to each point, always facing down. The arm picks up the cube, drops it in the tray and returns to its rest pose.
5. **Check.** A cube only counts as a success if its final position is that of a cube resting on the tray.

The cube is held only by the force and friction of the fingers, with no artificial constraint between gripper and cube.

## Results

Cubes that end up in the correct tray, over 50 different seeds per row:

| Cubes | `ARM_SPEED` | Sorted correctly |
|---|---|---|
| 6 | 2 | 300 of 300 (100%) |
| 6 | 5 | 268 of 300 (89%) |
| 10 | 2 | 497 of 500 (99%) |
| 10 | 5 | 448 of 500 (90%) |

Speed matters most: if the arm moves too fast, the cube slips out of the gripper on the way to the tray.

## Design decisions

- **Return to the rest pose after each cube.** Inverse kinematics searches for a solution starting from the current pose. Without this step, the arm drifts into awkward poses over several trips and hits the cubes on the way down.
- **One cell per cube.** Each tray is split into a grid sized for the cubes it will receive, so they don't land on top of each other.
- **Compare distances with a tolerance.** Two pieces at the same distance can give slightly different floating-point values, and the tie would go unnoticed.

## Limitations

- **Detections are perfect.** They come from the simulator, not from a camera, and the confidence is always 1.
- **The work area is an approximation.** It is a rectangle, but the real reach is closer to a ring and depends on the height and orientation of the gripper. Near the base (`x` ≈ 0.2 m) the arm fails to get down to the cube, so cubes are placed from `x` = 0.3 m.
- **There is no path planning.** The arm does not avoid obstacles; it relies on the space between cubes.
- **The number of cubes is limited.** At 12 cm apart, the area fits between 9 and 14 cubes depending on the seed. If you ask for more than fit, the program never finishes building the scene.

## Project structure

| File | Contents |
|---|---|
| `main.py` | Scene, arm control and main loop |
| `src/simulator.py` | `Detection` and `next_piece` |
| `tests/test_pieces.py` | Tests for the piece selection |

## Next steps

- Replace the simulator positions with OpenCV detections from an overhead camera.
- Retry a cube when the grasp fails.
