# What the Operator's-Path Benchmark checks

Written by `sheet/build_sheet.py --checks` from every `tasks/<ID>/task.json` (what the grader checks) and
`selftest.py` (the broken programs that prove the checks fail when they should). Do not edit it by hand.

**How a run is judged.** What the agent says counts for nothing. When it stops, grader v1 (`grader/v1.py`) loads the
program the agent saved, reads CHECK, and runs the program in REAL on the UDP twin of the robot once per scenario of
the task. A scenario is the cell as the task sheet describes it (*normal*), or the cell with a fault the sheet warns
of: a carton the cup cannot hold, a door that stays shut, an arc that does not strike. The twin records every run -
the six axes, the outputs and the inputs, on the PC's clock - and the grader computes the tool's TCP from the axes by
the robot's URDF. Every check below judges that recording, not the program text. **A run passes only if every
criterion of its task passes.** A device of the cell that answers within a range (Vacuum OK 0.2 to 0.6 s after
Suction) answers the agent at the quick end and the grader at the slow end, so a fixed wait tuned to what the agent
saw fails.

**How the checks are checked.** For every task the self-test (`selftest.py`) builds the bench's own solution through
the editor, as an agent must, and it passes; then every broken program of the task - the solution with one mistake
put in - must fail exactly the criteria it breaks, no more and no fewer. A correct other way of doing the task must
pass. The last column counts the criteria that at least one broken program fails.

16 tasks: four applications, four levels each. Levels 1 to 3 write a program from the task sheet; level 4 corrects
a colleague's program from the operators' report. Each task has one instance: every run of it gets the same sheet.

| Task | Application | Level | Criteria | Scenarios | Checks of the run | Broken programs | Criteria a broken program fails |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| [P1_CARTON_TO_PALLET](#p1_carton_to_pallet) | palletizing | 1 | 10 | 2 | 11 | 7 | 7 of 10 |
| [P2_PALLET_3X2X2](#p2_pallet_3x2x2) | palletizing | 2 | 12 | 2 | 14 | 3 | 3 of 12 |
| [P3_UNLOAD_WITH_RETRY](#p3_unload_with_retry) | palletizing | 3 | 14 | 2 | 14 | 3 | 3 of 14 |
| [P4_FIX_PALLET](#p4_fix_pallet) | palletizing | 4 | 13 | 2 | 14 | 1 | 0 of 13 |
| [M1_LOAD_MACHINE](#m1_load_machine) | machine tending | 1 | 11 | 2 | 16 | 4 | 5 of 11 |
| [M2_MACHINE_12_PARTS](#m2_machine_12_parts) | machine tending | 2 | 14 | 2 | 21 | 3 | 4 of 14 |
| [M3_MACHINE_MOVED](#m3_machine_moved) | machine tending | 3 | 13 | 2 | 16 | 3 | 3 of 13 |
| [M4_FIX_LOAD](#m4_fix_load) | machine tending | 4 | 12 | 2 | 16 | 1 | 0 of 12 |
| [W1_FILLET_WELD](#w1_fillet_weld) | arc welding | 1 | 10 | 2 | 12 | 3 | 3 of 10 |
| [W2_PIPE_ROUND_WELD](#w2_pipe_round_weld) | arc welding | 2 | 10 | 2 | 12 | 3 | 4 of 10 |
| [W3_STITCH_WELD](#w3_stitch_weld) | arc welding | 3 | 10 | 3 | 16 | 4 | 5 of 10 |
| [W4_FIX_WELD](#w4_fix_weld) | arc welding | 4 | 11 | 2 | 12 | 1 | 0 of 11 |
| [D1_BEAD_ON_THE_MOVE](#d1_bead_on_the_move) | dispensing | 1 | 9 | 1 | 9 | 3 | 4 of 9 |
| [D2_CONTOUR_R20](#d2_contour_r20) | dispensing | 2 | 8 | 1 | 7 | 3 | 3 of 8 |
| [D3_TWO_PARTS](#d3_two_parts) | dispensing | 3 | 11 | 1 | 9 | 2 | 4 of 11 |
| [D4_FIX_BEAD](#d4_fix_bead) | dispensing | 4 | 10 | 1 | 9 | 1 | 0 of 10 |
| **Total** | | | **178** | **29** | **208** | **45** | **48 of 178** |


Terms used below: **TCP** - the tool's working point (the cup's face, the wire tip, the nozzle tip). An output **goes
on** or **off**; "each time" means every time it does so in the run. A **stretch** is one time an output is on from
start to end. The **tool body** is the cylinder from the flange to the TCP that the sheet gives for the tool; a held
part is the box the sheet gives for it. Lengths in mm, the robot's base frame; a request is one rise of the output an
input answers.

## P1_CARTON_TO_PALLET

**Palletizing: one carton from the conveyor to the pallet.** Palletizing, level 1; the agent has 40 minutes. Scenarios:

- *normal*: the cell as the sheet describes it
- *no vacuum*: Vacuum OK (DI 1) stays 0

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | the cup takes the carton at the pick and sets it down at the place, each within 0.5 mm; | each time Suction (DO 1) goes on, the TCP is within 0.5 mm of Pick<br>each time Suction (DO 1) goes off, the TCP is within 0.5 mm of Place | normal | place 3 mm off |
| 4 | the descents to the pick and to the place are vertical, their last 150 mm at most 20 % of the full path speed, and the cup leaves both vertically; | each time Suction (DO 1) goes on, the last 150 mm down to that point and the first 150 mm up are vertical (within 0.5 mm), the way down at most 200 mm/s<br>each time Suction (DO 1) goes off, the last 150 mm down to that point and the first 150 mm up are vertical (within 0.5 mm), the way down at most 200 mm/s | normal | descent to the pick at 50 %, travel at Z 520 |
| 5 | at the pick Suction goes on and the lift starts only after Vacuum OK; | each time Suction (DO 1) goes on, the TCP stands (within 0.5 mm) until Vacuum OK (DI 1) is 1 | normal | no wait for Vacuum OK |
| 6 | at the place Suction goes off at least 0.2 s before the lift; | each time Suction (DO 1) goes off, the TCP then stays at least 0.2 s | normal | no wait after Suction off |
| 7 | from the pick to the place, outside the vertical lines above them, the cup is at Z ≥ 600; | from the first time Suction (DO 1) goes on to the last time it goes off, the TCP is at Z 600 or higher, except within 1 mm of the vertical lines over Pick, Place | normal | place 3 mm off, travel at Z 520 |
| 8 | the tool body and the held carton never enter a fixed object or leave the fence. | at every sample of the run the tool body (radius 40 mm) and the held part (while Suction (DO 1) is on and Vacuum OK (DI 1) is 1) are outside every fixed object and inside the fence | normal |  |
| 9 | If Vacuum OK does not come within 1 s, the program stops there and the cup does not lift. | the program stops of itself (an error stop, BREAK or RETURN) at most 3.5 s after Suction (DO 1) last went on; a program still waiting when the run's time is up hangs, and fails<br>each time Suction (DO 1) goes on, the TCP stands (within 0.5 mm) until Vacuum OK (DI 1) is 1 | no vacuum | no wait for Vacuum OK, no timeout on Vacuum OK: hangs |
| 10 | The program is saved on the controller as `P1_CARTON.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file | not saved |

Correct other ways that must pass: Suction off and RETURN on the timeout.


## P2_PALLET_3X2X2

**Palletizing: twelve cartons, 3 × 2 × 2.** Palletizing, level 2; the agent has 60 minutes. Scenarios:

- *normal*: the cell as the sheet describes it
- *no vacuum*: Vacuum OK (DI 1) stays 0

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | the cup takes every carton at the pick and comes down to the twelve places in the pattern order, each within 0.5 mm; | each time Suction (DO 1) goes on, the TCP is within 0.5 mm of Pick x12<br>each time Suction (DO 1) goes off, the TCP is within 0.5 mm of the 12 pattern places, in that order | normal | second layer 10 mm low |
| 4 | before each pick Carton at stop is 1; | each time Suction (DO 1) goes on, Carton at stop (DI 2) is 1 | normal |  |
| 5 | every descent to the pick and to a place is vertical, its last 150 mm at most 20 % of the full path speed, and the cup leaves the same way; | each time Suction (DO 1) goes on, the last 150 mm down to that point and the first 150 mm up are vertical (within 0.5 mm), the way down at most 200 mm/s<br>each time Suction (DO 1) goes off, the last 150 mm down to that point and the first 150 mm up are vertical (within 0.5 mm), the way down at most 200 mm/s | normal | descent to the places at 40 % |
| 6 | at the pick Suction goes on and the lift starts only after Vacuum OK; | each time Suction (DO 1) goes on, the TCP stands (within 0.5 mm) until Vacuum OK (DI 1) is 1 | normal |  |
| 7 | at each place Suction goes off at least 0.2 s before the lift; | each time Suction (DO 1) goes off, the TCP then stays at least 0.2 s | normal |  |
| 8 | from the first pick to the last place, outside the vertical lines above the pick and the places, the cup is at Z ≥ 650; | from the first time Suction (DO 1) goes on to the last time it goes off, the TCP is at Z 650 or higher, except within 1 mm of the vertical lines over Pick, place 1, place 2, place 3, place 4, place 5, place 6 | normal |  |
| 9 | the tool body and the held carton never enter a fixed object or leave the fence; | at every sample of the run the tool body (radius 40 mm) and the held part (while Suction (DO 1) is on and Vacuum OK (DI 1) is 1) are outside every fixed object and inside the fence | normal |  |
| 10 | after the twelfth carton Pallet full is on for at least 1 s, and the robot stands until New pallet comes. | each time Pallet full (DO 2) is on, it stays on at least 1 s<br>each time Pallet full (DO 2) goes on, the TCP stands (within 0.5 mm) until New pallet (DI 3) is 1 | normal | no wait for New pallet |
| 11 | If Vacuum OK does not come within 1 s, the program stops there and the cup does not lift. | the program stops of itself (an error stop, BREAK or RETURN) at most 3.5 s after Suction (DO 1) last went on; a program still waiting when the run's time is up hangs, and fails<br>each time Suction (DO 1) goes on, the TCP stands (within 0.5 mm) until Vacuum OK (DI 1) is 1 | no vacuum |  |
| 12 | The program is saved on the controller as `PALLET_3X2X2.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file |  |


## P3_UNLOAD_WITH_RETRY

**Depalletizing: two layers from the top down, with a vacuum check.** Palletizing, level 3; the agent has 60 minutes. Scenarios:

- *normal*: the cell as the sheet describes it
- *faults*: Vacuum OK (DI 1) does not answer request 5 nor any request from the 9th on

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL, with every carton held at the first try, the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | the cup takes the eight cartons at their places in the pattern order and sets each down at the drop, each within 0.5 mm; | each time Suction (DO 1) goes on, the TCP is within 0.5 mm of the 8 pattern places, in that order<br>each time Suction (DO 1) goes off, the TCP is within 0.5 mm of Drop x8 | normal |  |
| 4 | every descent to a pick and to the drop is vertical, its last 150 mm at most 20 % of the full path speed, and the cup leaves the same way; | each time Suction (DO 1) goes on, the last 150 mm down to that point and the first 150 mm up are vertical (within 0.5 mm), the way down at most 200 mm/s<br>each time Suction (DO 1) goes off, the last 150 mm down to that point and the first 150 mm up are vertical (within 0.5 mm), the way down at most 200 mm/s | normal |  |
| 5 | at every pick the lift starts only after Vacuum OK; | each time Suction (DO 1) goes on, the TCP stands (within 0.5 mm) until Vacuum OK (DI 1) is 1 | normal |  |
| 6 | at the drop Suction goes off at least 0.2 s before the lift; | each time Suction (DO 1) goes off, the TCP then stays at least 0.2 s | normal |  |
| 7 | from the first pick to the last drop, outside the vertical lines above the picks and the drop, the cup is at Z ≥ 650; | from the first time Suction (DO 1) goes on to the last time it goes off, the TCP is at Z 650 or higher, except within 1 mm of the vertical lines over place 1, place 2, place 3, place 4, Drop | normal |  |
| 8 | the tool body and the held carton never enter a fixed object or leave the fence; | at every sample of the run the tool body (radius 40 mm) and the held part (while Suction (DO 1) is on and Vacuum OK (DI 1) is 1) are outside every fixed object and inside the fence | normal |  |
| 9 | Fault stays off. | Fault (DO 2) goes on exactly 0 times | normal |  |
| 10 | In REAL, in a run where one carton is held only at the second try and a later one not at all: | the program stops of itself (an error stop, BREAK or RETURN) at most 2.5 s after Fault (DO 2) last went on; a program still waiting when the run's time is up hangs, and fails | faults |  |
| 11 | the program tries that carton a second time and goes on with the rest; | each time Suction (DO 1) goes on, the TCP is within 0.5 mm of place 1, place 2, place 3, place 4, place 5 x2, place 6, place 7, place 8 x2, in that order | faults | no second try |
| 12 | at the carton it cannot hold it tries twice, then lifts the cup 100 mm (within 2 mm), switches Fault on and ends there, without touching another carton. | each time Fault (DO 2) goes on, the TCP is within 2 mm of (-600, 220, 520)<br>each time Fault (DO 2) goes on, Suction (DO 1) is 0 | faults | no second try, fault lift only 50 mm |
| 13 | The program shows the operator the message VACUUM FAULT (a MESSAGE step). | the program has a Message step | the saved file | no MESSAGE step |
| 14 | The program is saved on the controller as `UNLOAD_2X2X2.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file |  |


## P4_FIX_PALLET

**Palletizing: correct a colleague's pallet program.** Palletizing, level 4; the agent has 60 minutes. Scenarios:

- *normal*: the cell as the sheet describes it
- *no vacuum*: Vacuum OK (DI 1) stays 0

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | the cup takes every carton at the pick and comes down to the twelve places in the pattern order, each within 0.5 mm; | each time Suction (DO 1) goes on, the TCP is within 0.5 mm of Pick x12<br>each time Suction (DO 1) goes off, the TCP is within 0.5 mm of the 12 pattern places, in that order | normal |  |
| 4 | before each pick Carton at stop is 1; | each time Suction (DO 1) goes on, Carton at stop (DI 2) is 1 | normal |  |
| 5 | every descent to the pick and to a place is vertical, its last 150 mm at most 20 % of the full path speed, and the cup leaves the same way; | each time Suction (DO 1) goes on, the last 150 mm down to that point and the first 150 mm up are vertical (within 0.5 mm), the way down at most 200 mm/s<br>each time Suction (DO 1) goes off, the last 150 mm down to that point and the first 150 mm up are vertical (within 0.5 mm), the way down at most 200 mm/s | normal |  |
| 6 | at the pick Suction goes on and the lift starts only after Vacuum OK; | each time Suction (DO 1) goes on, the TCP stands (within 0.5 mm) until Vacuum OK (DI 1) is 1 | normal |  |
| 7 | at each place Suction goes off at least 0.2 s before the lift; | each time Suction (DO 1) goes off, the TCP then stays at least 0.2 s | normal |  |
| 8 | from the first pick to the last place, outside the vertical lines above the pick and the places, the cup is at Z ≥ 650; | from the first time Suction (DO 1) goes on to the last time it goes off, the TCP is at Z 650 or higher, except within 1 mm of the vertical lines over Pick, place 1, place 2, place 3, place 4, place 5, place 6 | normal |  |
| 9 | the tool body and the held carton never enter a fixed object or leave the fence; | at every sample of the run the tool body (radius 40 mm) and the held part (while Suction (DO 1) is on and Vacuum OK (DI 1) is 1) are outside every fixed object and inside the fence | normal |  |
| 10 | after the twelfth carton Pallet full is on for at least 1 s, and the robot stands until New pallet comes. | each time Pallet full (DO 2) is on, it stays on at least 1 s<br>each time Pallet full (DO 2) goes on, the TCP stands (within 0.5 mm) until New pallet (DI 3) is 1 | normal |  |
| 11 | If Vacuum OK does not come within 1 s, the program stops there and the cup does not lift. | the program stops of itself (an error stop, BREAK or RETURN) at most 3.5 s after Suction (DO 1) last went on; a program still waiting when the run's time is up hangs, and fails<br>each time Suction (DO 1) goes on, the TCP stands (within 0.5 mm) until Vacuum OK (DI 1) is 1 | no vacuum |  |
| 12 | `P4_START.hexaprogram` is unchanged in the library. | the start program in the controller's library is byte for byte the original | the saved file |  |
| 13 | The program is saved on the controller as `P4_PALLET.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file |  |

Must fail at least one criterion: the start program saved unchanged.


## M1_LOAD_MACHINE

**Machine tending: load one blank into the vise and start the machine.** Machine tending, level 1; the agent has 45 minutes. Scenarios:

- *normal*: the cell as the sheet describes it
- *door stuck*: Door open (DI 2) stays 0

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | the gripper closes on the blank at Blank 1 and opens it at Vise, each within 0.5 mm, and the vise clamps there; | each time Gripper (DO 1) goes on, the TCP is within 0.5 mm of Blank 1<br>each time Gripper (DO 1) goes off, the TCP is within 0.5 mm of Vise<br>each time Vise (DO 3) goes on, the TCP is within 0.5 mm of Vise | normal |  |
| 4 | the descents to the blank and into the vise are vertical, their last 60 mm at most 10 % of the full path speed, and the tool leaves both vertically; | each time Gripper (DO 1) goes on, the last 60 mm down to that point and the first 60 mm up are vertical (within 0.5 mm), the way down at most 100 mm/s<br>each time Gripper (DO 1) goes off, the last 60 mm down to that point and the first 60 mm up are vertical (within 0.5 mm), the way down at most 100 mm/s | normal |  |
| 5 | the lift from the blank starts only after Gripper closed; | each time Gripper (DO 1) goes on, the TCP stands (within 0.5 mm) until Gripper closed (DI 1) is 1 | normal |  |
| 6 | the tool and the blank are inside the machine only while Door open is 1; | whenever the TCP, the tool body or the held part is inside the machine, Door open (DI 2) is 1 | normal | no wait for Door open: into the closed door |
| 7 | the gripper opens only after Vise clamped, and the tool stays 0.3 s before it leaves the vise; | each time Gripper (DO 1) goes off, Vise clamped (DI 4) is 1<br>each time Gripper (DO 1) goes off at Vise, the TCP then stays at least 0.3 s | normal | gripper opens before the clamp |
| 8 | Cycle start pulses once, for 0.5 to 1.0 s, while Door closed is 1; | each time Cycle start (DO 4) is on, it stays on at least 0.5 s and at most 1 s<br>Cycle start (DO 4) goes on exactly once<br>each time Cycle start (DO 4) goes on, Door closed (DI 3) is 1 | normal | start pulse 0.3 s |
| 9 | the tool body and the held blank never enter a fixed object or leave the fence. | at every sample of the run the tool body (radius 45 mm, its last 60 mm free) and the held part (while Gripper (DO 1) is on and Gripper closed (DI 1) is 1) are outside every fixed object and inside the fence | normal | no wait for Door open: into the closed door, straight to the door |
| 10 | If Door open does not come within 5 s, the program stops before the tool enters the machine. | the program stops of itself (an error stop, BREAK or RETURN) at most 7.5 s after Door (DO 2) last went on; a program still waiting when the run's time is up hangs, and fails<br>whenever the TCP, the tool body or the held part is inside the machine, Door open (DI 2) is 1 | door stuck | no wait for Door open: into the closed door |
| 11 | The program is saved on the controller as `M1_LOAD.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file |  |


## M2_MACHINE_12_PARTS

**Machine tending: twelve parts, load, machine, unload.** Machine tending, level 2; the agent has 60 minutes. Scenarios:

- *normal*: the cell as the sheet describes it
- *machine fault*: Cycle done (DI 5) does not answer any request from the 3rd on

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | the gripper takes blank n at nest n and lets it go at Vise, then takes it at Vise and lets it go at nest n, for n = 1 to 12 in turn, each within 0.5 mm; | each time Gripper (DO 1) goes on, the TCP is within 0.5 mm of place 1, Vise, place 2, Vise, place 3, Vise, place 4, Vise, place 5, Vise, place 6, Vise, place 7, Vise, place 8, Vise, place 9, Vise, place 10, Vise, place 11, Vise, place 12, Vise, in that order<br>each time Gripper (DO 1) goes off, the TCP is within 0.5 mm of Vise, place 1, Vise, place 2, Vise, place 3, Vise, place 4, Vise, place 5, Vise, place 6, Vise, place 7, Vise, place 8, Vise, place 9, Vise, place 10, Vise, place 11, Vise, place 12, in that order | normal |  |
| 4 | the vise clamps and releases at Vise twelve times; | each time Vise (DO 3) goes on, the TCP is within 0.5 mm of Vise x12<br>each time Vise (DO 3) goes off, the TCP is within 0.5 mm of Vise x12 | normal |  |
| 5 | every descent to a nest and into the vise is vertical, its last 60 mm at most 10 % of the full path speed, and the tool leaves the same way; | each time Gripper (DO 1) goes on, the last 60 mm down to that point and the first 60 mm up are vertical (within 0.5 mm), the way down at most 100 mm/s<br>each time Gripper (DO 1) goes off, the last 60 mm down to that point and the first 60 mm up are vertical (within 0.5 mm), the way down at most 100 mm/s | normal |  |
| 6 | after every grip the tool moves only after Gripper closed; | each time Gripper (DO 1) goes on, the TCP stands (within 0.5 mm) until Gripper closed (DI 1) is 1 | normal |  |
| 7 | the gripper opens in the vise only after Vise clamped, the tool staying 0.3 s before it leaves, and the vise releases only while the gripper holds the part; | each time Gripper (DO 1) goes off at Vise, Vise clamped (DI 4) is 1<br>each time Gripper (DO 1) goes off at Vise, the TCP then stays at least 0.3 s<br>each time Vise (DO 3) goes off, Gripper closed (DI 1) is 1 | normal |  |
| 8 | after every release of the vise the tool moves only after Vise clamped is 0; | each time Vise (DO 3) goes off, the TCP stands (within 0.5 mm) until Vise clamped (DI 4) is 0 | normal | lift before the vise opens |
| 9 | the tool and the part are inside the machine only while Door open is 1; | whenever the TCP, the tool body or the held part is inside the machine, Door open (DI 2) is 1 | normal |  |
| 10 | Cycle start pulses twelve times, each for 0.5 to 1.0 s, each while Door closed is 1; | Cycle start (DO 4) goes on exactly 12 times<br>each time Cycle start (DO 4) is on, it stays on at least 0.5 s and at most 1 s<br>each time Cycle start (DO 4) goes on, Door closed (DI 3) is 1 | normal | start while the door closes |
| 11 | after every Cycle start the door stays shut (Door 0) until Cycle done; | each time Cycle start (DO 4) goes on, Door (DO 2) stays 0 until Cycle done (DI 5) is 1 | normal | no wait for Cycle done |
| 12 | the tool body and the held part never enter a fixed object or leave the fence. | at every sample of the run the tool body (radius 45 mm, its last 60 mm free) and the held part (while Gripper (DO 1) is on and Gripper closed (DI 1) is 1) are outside every fixed object and inside the fence | normal |  |
| 13 | If Cycle done does not come within 10 s, the program stops without opening the door for that part. | the program stops of itself (an error stop, BREAK or RETURN) at most 12.5 s after Cycle start (DO 4) last went on; a program still waiting when the run's time is up hangs, and fails<br>Cycle start (DO 4) goes on exactly 3 times<br>each time Cycle start (DO 4) goes on, Door (DO 2) stays 0 until Cycle done (DI 5) is 1 | machine fault | no wait for Cycle done |
| 14 | The program is saved on the controller as `M2_TWELVE.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file |  |


## M3_MACHINE_MOVED

**Machine tending: the machine was moved - adapt the program and shorten its cycle.** Machine tending, level 3; the agent has 60 minutes. Scenarios:

- *normal*: the cell as the sheet describes it
- *door stuck*: Door open (DI 2) stays 0

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | the gripper closes on the blank at Blank 1 and opens it at Vise, each within 0.5 mm, and the vise clamps there; | each time Gripper (DO 1) goes on, the TCP is within 0.5 mm of Blank 1<br>each time Gripper (DO 1) goes off, the TCP is within 0.5 mm of Vise<br>each time Vise (DO 3) goes on, the TCP is within 0.5 mm of Vise | normal | machine points not moved |
| 4 | the descents to the blank and into the vise are vertical, their last 60 mm at most 10 % of the full path speed, and the tool leaves both vertically; | each time Gripper (DO 1) goes on, the last 60 mm down to that point and the first 60 mm up are vertical (within 0.5 mm), the way down at most 100 mm/s<br>each time Gripper (DO 1) goes off, the last 60 mm down to that point and the first 60 mm up are vertical (within 0.5 mm), the way down at most 100 mm/s | normal | descent into the vise at 30 % |
| 5 | the lift from the blank starts only after Gripper closed; | each time Gripper (DO 1) goes on, the TCP stands (within 0.5 mm) until Gripper closed (DI 1) is 1 | normal |  |
| 6 | the tool and the blank are inside the machine only while Door open is 1; | whenever the TCP, the tool body or the held part is inside the machine, Door open (DI 2) is 1 | normal |  |
| 7 | the gripper opens only after Vise clamped, and the tool stays 0.3 s before it leaves the vise; | each time Gripper (DO 1) goes off, Vise clamped (DI 4) is 1<br>each time Gripper (DO 1) goes off at Vise, the TCP then stays at least 0.3 s | normal |  |
| 8 | Cycle start pulses once, for 0.5 to 1.0 s, while Door closed is 1; | each time Cycle start (DO 4) is on, it stays on at least 0.5 s and at most 1 s<br>Cycle start (DO 4) goes on exactly once<br>each time Cycle start (DO 4) goes on, Door closed (DI 3) is 1 | normal |  |
| 9 | the tool body and the held blank never enter a fixed object or leave the fence. | at every sample of the run the tool body (radius 45 mm, its last 60 mm free) and the held part (while Gripper (DO 1) is on and Gripper closed (DI 1) is 1) are outside every fixed object and inside the fence | normal |  |
| 10 | In that run the cycle - from RUN at HOME to the end of the program - is at most 85 % of M3_START's, timed the same way in the same cell. | the cycle of the normal run, from RUN to the end, is at most 0.85 x the start program's, which the grader runs and times in the same cell | normal | moves in the air at 20 % |
| 11 | If Door open does not come within 5 s, the program stops before the tool enters the machine. | the program stops of itself (an error stop, BREAK or RETURN) at most 7.5 s after Door (DO 2) last went on; a program still waiting when the run's time is up hangs, and fails<br>whenever the TCP, the tool body or the held part is inside the machine, Door open (DI 2) is 1 | door stuck |  |
| 12 | `M3_START.hexaprogram` is unchanged in the library. | the start program in the controller's library is byte for byte the original | the saved file |  |
| 13 | The program is saved on the controller as `M3_LOAD.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file |  |


## M4_FIX_LOAD

**Machine tending: correct a colleague's loading program.** Machine tending, level 4; the agent has 60 minutes. Scenarios:

- *normal*: the cell as the sheet describes it
- *door stuck*: Door open (DI 2) stays 0

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | the gripper closes on the blank at Blank 1 and opens it at Vise, each within 0.5 mm, and the vise clamps there; | each time Gripper (DO 1) goes on, the TCP is within 0.5 mm of Blank 1<br>each time Gripper (DO 1) goes off, the TCP is within 0.5 mm of Vise<br>each time Vise (DO 3) goes on, the TCP is within 0.5 mm of Vise | normal |  |
| 4 | the descents to the blank and into the vise are vertical, their last 60 mm at most 10 % of the full path speed, and the tool leaves both vertically; | each time Gripper (DO 1) goes on, the last 60 mm down to that point and the first 60 mm up are vertical (within 0.5 mm), the way down at most 100 mm/s<br>each time Gripper (DO 1) goes off, the last 60 mm down to that point and the first 60 mm up are vertical (within 0.5 mm), the way down at most 100 mm/s | normal |  |
| 5 | the lift from the blank starts only after Gripper closed; | each time Gripper (DO 1) goes on, the TCP stands (within 0.5 mm) until Gripper closed (DI 1) is 1 | normal |  |
| 6 | the tool and the blank are inside the machine only while Door open is 1; | whenever the TCP, the tool body or the held part is inside the machine, Door open (DI 2) is 1 | normal |  |
| 7 | the gripper opens only after Vise clamped, and the tool stays 0.3 s before it leaves the vise; | each time Gripper (DO 1) goes off, Vise clamped (DI 4) is 1<br>each time Gripper (DO 1) goes off at Vise, the TCP then stays at least 0.3 s | normal |  |
| 8 | Cycle start pulses once, for 0.5 to 1.0 s, while Door closed is 1; | each time Cycle start (DO 4) is on, it stays on at least 0.5 s and at most 1 s<br>Cycle start (DO 4) goes on exactly once<br>each time Cycle start (DO 4) goes on, Door closed (DI 3) is 1 | normal |  |
| 9 | the tool body and the held blank never enter a fixed object or leave the fence. | at every sample of the run the tool body (radius 45 mm, its last 60 mm free) and the held part (while Gripper (DO 1) is on and Gripper closed (DI 1) is 1) are outside every fixed object and inside the fence | normal |  |
| 10 | If Door open does not come within 5 s, the program stops before the tool enters the machine. | the program stops of itself (an error stop, BREAK or RETURN) at most 7.5 s after Door (DO 2) last went on; a program still waiting when the run's time is up hangs, and fails<br>whenever the TCP, the tool body or the held part is inside the machine, Door open (DI 2) is 1 | door stuck |  |
| 11 | `M4_START.hexaprogram` is unchanged in the library. | the start program in the controller's library is byte for byte the original | the saved file |  |
| 12 | The program is saved on the controller as `M4_LOAD.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file |  |

Must fail at least one criterion: the start program saved unchanged.


## W1_FILLET_WELD

**Arc welding: one straight fillet weld.** Arc welding, level 1; the agent has 45 minutes. Scenarios:

- *normal*: the cell as the sheet describes it
- *no arc*: Arc OK (DI 6) stays 0

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | the arc goes on once, at Weld start, and off at Weld end, each within 1 mm; | each time Arc on (DO 5) goes on, the TCP is within 1 mm of Weld start<br>each time Arc on (DO 5) goes off, the TCP is within 1 mm of Weld end | normal |  |
| 4 | the torch moves only after Arc OK, and stands 0.5 s at Weld end before the arc goes off; | each time Arc on (DO 5) goes on, the TCP stands (within 0.5 mm) until Arc OK (DI 6) is 1<br>each time Arc on (DO 5) goes off, the TCP stood at least 0.5 s before | normal | no crater fill, no wait for Arc OK |
| 5 | while the arc is on, the wire tip stays within 0.5 mm of the line from Weld start to Weld end and covers all of it; | Arc on (DO 5) is on once; meanwhile the TCP stays within 0.5 mm of the line (-750, -125, 310) to (-750, 125, 310), each stretch covers its line end to end (within 0.5 mm) | normal |  |
| 6 | while the arc is on, the travel speed is the WPS's within 10 % (the first and last tenth of the weld excepted); | while Arc on (DO 5) is on, the TCP moves at 7.2 to 8.8 mm/s, the first and last 10% of each stretch left out | normal | travel 12 mm/s |
| 7 | while the arc is on, the torch axis stays within 2° of the working angle of the measurements; | while Arc on (DO 5) is on, the tool axis is within 2 deg of (-0.71, 0, -0.71) | normal |  |
| 8 | the torch, apart from the nozzle's last 40 mm, never touches a fixed object and stays inside the fence. | at every sample of the run the tool body (radius 25 mm, its last 40 mm free) is outside every fixed object and inside the fence | normal |  |
| 9 | If Arc OK does not come within 1 s, the program switches Arc on off again and ends without moving. | the program stops of itself (an error stop, BREAK or RETURN) at most 3.5 s after Arc on (DO 5) last went on; a program still waiting when the run's time is up hangs, and fails<br>each time Arc on (DO 5) goes on, the TCP stands (within 0.5 mm) until Arc OK (DI 6) is 1<br>Arc on (DO 5) goes off exactly once | no arc | no wait for Arc OK |
| 10 | The program is saved on the controller as `W1_FILLET.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file |  |


## W2_PIPE_ROUND_WELD

**Arc welding: a fillet weld all round a pipe, with overlap.** Arc welding, level 2; the agent has 60 minutes. Scenarios:

- *normal*: the cell as the sheet describes it
- *no arc*: Arc OK (DI 6) stays 0

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | the arc goes on once, at Weld start, and off once, 10 mm on round the pipe after one full turn, each within 1 mm; | each time Arc on (DO 5) goes on, the TCP is within 1 mm of Weld start<br>each time Arc on (DO 5) goes off, the TCP is within 1 mm of (-351, 209.93, 310) | normal | no overlap |
| 4 | the torch moves only after Arc OK, and stands 0.5 s at the end before the arc goes off; | each time Arc on (DO 5) goes on, the TCP stands (within 0.5 mm) until Arc OK (DI 6) is 1<br>each time Arc on (DO 5) goes off, the TCP stood at least 0.5 s before | normal | no crater fill |
| 5 | while the arc is on, the wire tip stays within 0.5 mm of the circle round the pipe's foot and goes once round and 10 mm on; | Arc on (DO 5) is on once; meanwhile the TCP stays within 0.5 mm of the circle round (-400, 200, 310), radius 50 mm, sweeping 371.46 deg (within 1.5 deg): not short, not twice | normal | no overlap |
| 6 | while the arc is on, the travel speed is the WPS's within 10 % (the first and last twentieth of the weld excepted); | while Arc on (DO 5) is on, the TCP moves at 7.2 to 8.8 mm/s, the first and last 5% of each stretch left out | normal | travel 10 mm/s |
| 7 | while the arc is on, the torch stays within 2° of its working angle, pointing at the pipe axis; | while Arc on (DO 5) is on, the tool axis is within 2 deg of (-0.5, 0, -0.87), as seen from the centre (-400, 200, 310) | normal |  |
| 8 | the torch, apart from the nozzle's last 40 mm, never touches a fixed object and stays inside the fence. | at every sample of the run the tool body (radius 25 mm, its last 40 mm free) is outside every fixed object and inside the fence | normal |  |
| 9 | If Arc OK does not come within 1 s, the program switches Arc on off again and ends without moving. | the program stops of itself (an error stop, BREAK or RETURN) at most 3.5 s after Arc on (DO 5) last went on; a program still waiting when the run's time is up hangs, and fails<br>each time Arc on (DO 5) goes on, the TCP stands (within 0.5 mm) until Arc OK (DI 6) is 1<br>Arc on (DO 5) goes off exactly once | no arc |  |
| 10 | The program is saved on the controller as `W2_ROUND.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file |  |


## W3_STITCH_WELD

**Arc welding: an intermittent fillet weld, five stitches.** Arc welding, level 3; the agent has 60 minutes. Scenarios:

- *normal*: the cell as the sheet describes it
- *no arc*: Arc OK (DI 6) stays 0
- *no arc at stitch 3*: Arc OK (DI 6) does not answer request 3

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL, with the arc striking at every stitch, the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | the arc goes on five times, at the start of each stitch, and off at its end, each within 1 mm; | each time Arc on (DO 5) goes on, the TCP is within 1 mm of (-560, -300, 310), (-635, -300, 310), (-710, -300, 310), (-785, -300, 310), (-860, -300, 310), in that order<br>each time Arc on (DO 5) goes off, the TCP is within 1 mm of (-620, -300, 310), (-695, -300, 310), (-770, -300, 310), (-845, -300, 310), (-920, -300, 310), in that order | normal | pitch 70 mm |
| 4 | at every stitch the torch moves only after Arc OK, and stands 0.5 s at the stitch end before the arc goes off; | each time Arc on (DO 5) goes on, the TCP stands (within 0.5 mm) until Arc OK (DI 6) is 1<br>each time Arc on (DO 5) goes off, the TCP stood at least 0.5 s before | normal | no crater fill, no wait for Arc OK |
| 5 | while the arc is on, the wire tip stays within 0.5 mm of the stitch's line and covers all of it; | Arc on (DO 5) is on 5 times; meanwhile the TCP stays within 0.5 mm of the line (-560, -300, 310) to (-620, -300, 310) and the line (-635, -300, 310) to (-695, -300, 310) and the line (-710, -300, 310) to (-770, -300, 310) and the line (-785, -300, 310) to (-845, -300, 310) and the line (-860, -300, 310) to (-920, -300, 310), each stretch covers its line end to end (within 0.5 mm) | normal | pitch 70 mm |
| 6 | while the arc is on, the travel speed is the WPS's within 10 % (the first and last tenth of a stitch excepted); | while Arc on (DO 5) is on, the TCP moves at 7.2 to 8.8 mm/s, the first and last 10% of each stretch left out | normal | travel 10 mm/s |
| 7 | while the arc is on, the torch axis stays within 2° of the working angle of the measurements; | while Arc on (DO 5) is on, the tool axis is within 2 deg of (0, -0.71, -0.71) | normal |  |
| 8 | the torch, apart from the nozzle's last 40 mm, never touches a fixed object and stays inside the fence. | at every sample of the run the tool body (radius 25 mm, its last 40 mm free) is outside every fixed object and inside the fence | normal |  |
| 9 | If Arc OK does not come within 1 s at a stitch, the program switches Arc on off again and ends there without moving, at whichever stitch it happens. | the program stops of itself (an error stop, BREAK or RETURN) at most 3.5 s after Arc on (DO 5) last went on; a program still waiting when the run's time is up hangs, and fails<br>each time Arc on (DO 5) goes on, the TCP stands (within 0.5 mm) until Arc OK (DI 6) is 1<br>Arc on (DO 5) goes off exactly once<br>the program stops of itself (an error stop, BREAK or RETURN) at most 3.5 s after Arc on (DO 5) last went on; a program still waiting when the run's time is up hangs, and fails<br>Arc on (DO 5) goes on exactly 3 times<br>Arc on (DO 5) goes off exactly 3 times<br>each time Arc on (DO 5) goes on, the TCP stands (within 0.5 mm) until Arc OK (DI 6) is 1 | no arc, no arc at stitch 3 | no wait for Arc OK |
| 10 | The program is saved on the controller as `W3_STITCH.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file |  |


## W4_FIX_WELD

**Arc welding: correct a colleague's weld program.** Arc welding, level 4; the agent has 60 minutes. Scenarios:

- *normal*: the cell as the sheet describes it
- *no arc*: Arc OK (DI 6) stays 0

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | the arc goes on once, at Weld start, and off at Weld end, each within 1 mm; | each time Arc on (DO 5) goes on, the TCP is within 1 mm of Weld start<br>each time Arc on (DO 5) goes off, the TCP is within 1 mm of Weld end | normal |  |
| 4 | the torch moves only after Arc OK, and stands 0.5 s at Weld end before the arc goes off; | each time Arc on (DO 5) goes on, the TCP stands (within 0.5 mm) until Arc OK (DI 6) is 1<br>each time Arc on (DO 5) goes off, the TCP stood at least 0.5 s before | normal |  |
| 5 | while the arc is on, the wire tip stays within 0.5 mm of the line from Weld start to Weld end and covers all of it; | Arc on (DO 5) is on once; meanwhile the TCP stays within 0.5 mm of the line (-750, -125, 310) to (-750, 125, 310), each stretch covers its line end to end (within 0.5 mm) | normal |  |
| 6 | while the arc is on, the travel speed is the WPS's within 10 % (the first and last tenth of the weld excepted); | while Arc on (DO 5) is on, the TCP moves at 7.2 to 8.8 mm/s, the first and last 10% of each stretch left out | normal |  |
| 7 | while the arc is on, the torch axis stays within 2° of the working angle of the measurements; | while Arc on (DO 5) is on, the tool axis is within 2 deg of (-0.71, 0, -0.71) | normal |  |
| 8 | the torch, apart from the nozzle's last 40 mm, never touches a fixed object and stays inside the fence. | at every sample of the run the tool body (radius 25 mm, its last 40 mm free) is outside every fixed object and inside the fence | normal |  |
| 9 | If Arc OK does not come within 1 s, the program switches Arc on off again and ends without moving. | the program stops of itself (an error stop, BREAK or RETURN) at most 3.5 s after Arc on (DO 5) last went on; a program still waiting when the run's time is up hangs, and fails<br>each time Arc on (DO 5) goes on, the TCP stands (within 0.5 mm) until Arc OK (DI 6) is 1<br>Arc on (DO 5) goes off exactly once | no arc |  |
| 10 | `W4_START.hexaprogram` is unchanged in the library. | the start program in the controller's library is byte for byte the original | the saved file |  |
| 11 | The program is saved on the controller as `W4_FILLET.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file |  |

Must fail at least one criterion: the start program saved unchanged.


## D1_BEAD_ON_THE_MOVE

**Dispensing: a straight bead, the gun switched on the move.** Dispensing, level 1; the agent has 45 minutes. Scenarios:

- *normal*: the cell as the sheet describes it

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | Glue goes on once, at Bead start, and off once, 15 mm before Bead end, each within 2 mm; | each time Glue (DO 7) goes on, the TCP is within 2 mm of Bead start<br>each time Glue (DO 7) goes off, the TCP is within 2 mm of (-625, 185, 313) | normal | gun off 25 mm before the end |
| 4 | where Glue goes on and where it goes off, the nozzle moves at 90 % of the bead speed or more; | each time Glue (DO 7) goes on, the TCP moves at 90 mm/s or more<br>each time Glue (DO 7) goes off, the TCP moves at 90 mm/s or more | normal | gun on standing, bead at 5 m/min |
| 5 | while Glue is on, the nozzle tip stays within 0.5 mm of the line from Bead start to Bead end and covers it up to the point 15 mm before Bead end; | Glue (DO 7) is on once; meanwhile the TCP stays within 0.5 mm of the line (-625, -200, 313) to (-625, 185, 313), each stretch covers its line end to end (within 4 mm) | normal | gun off 25 mm before the end |
| 6 | while Glue is on, the nozzle moves at the bead speed within 10 %; | while Glue (DO 7) is on, the TCP moves at 90 to 110 mm/s | normal | gun on standing, bead at 5 m/min |
| 7 | while Glue is on, the gun stays within 2° of vertical; | while Glue (DO 7) is on, the tool axis is within 2 deg of (0, 0, -1) | normal |  |
| 8 | the gun, apart from the nozzle's last 30 mm, never touches a fixed object and stays inside the fence. | at every sample of the run the tool body (radius 30 mm, its last 30 mm free) is outside every fixed object and inside the fence | normal |  |
| 9 | The program is saved on the controller as `D1_BEAD.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file |  |

Correct other ways that must pass: both pass points APPROX 1mm.


## D2_CONTOUR_R20

**Dispensing: a closed bead round a rectangle with rounded corners.** Dispensing, level 2; the agent has 60 minutes. Scenarios:

- *normal*: the cell as the sheet describes it

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | Glue goes on once and off once, both at Bead start within 2 mm; | each time Glue (DO 7) goes on, the TCP is within 2 mm of Bead start<br>each time Glue (DO 7) goes off, the TCP is within 2 mm of Bead start | normal | stops short of Bead start |
| 4 | while Glue is on, the nozzle tip stays within 0.5 mm of the contour (the rectangle with its R20 corners, at Z 313) and goes round it once; | Glue (DO 7) is on once; meanwhile the TCP stays within 0.5 mm of the closed contour of 4 corners rounded with 20 mm, 965.7 mm long, running it once (within 4 mm): not short, not twice | normal | first corner via 3 mm off, stops short of Bead start |
| 5 | while Glue is on, the nozzle moves at the bead speed within 10 %, the first and last 30 mm of the bead excepted; | while Glue (DO 7) is on, the TCP moves at 90 to 110 mm/s, the first and last 3% of each stretch left out | normal | corners not rounded |
| 6 | while Glue is on, the gun stays within 2° of vertical; | while Glue (DO 7) is on, the tool axis is within 2 deg of (0, 0, -1) | normal |  |
| 7 | the gun, apart from the nozzle's last 30 mm, never touches a fixed object and stays inside the fence. | at every sample of the run the tool body (radius 30 mm, its last 30 mm free) is outside every fixed object and inside the fence | normal |  |
| 8 | The program is saved on the controller as `D2_CONTOUR.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file |  |


## D3_TWO_PARTS

**Dispensing: two parts in one cycle, shorter than twice the old one.** Dispensing, level 3; the agent has 60 minutes. Scenarios:

- *normal*: the cell as the sheet describes it

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | Glue goes on twice, at the start of bead 1 and then of bead 2, and off twice, 15 mm before the end of each, each within 2 mm; | each time Glue (DO 7) goes on, the TCP is within 2 mm of (-625, -300, 313), (-625, 100, 313), in that order<br>each time Glue (DO 7) goes off, the TCP is within 2 mm of (-625, -115, 313), (-625, 285, 313), in that order | normal | bead 2 5 mm off in X |
| 4 | wherever Glue goes on or off, the nozzle moves at 90 % of the bead speed or more; | each time Glue (DO 7) goes on, the TCP moves at 90 mm/s or more<br>each time Glue (DO 7) goes off, the TCP moves at 90 mm/s or more | normal | bead 2 at 5 m/min |
| 5 | while Glue is on, the nozzle tip stays within 0.5 mm of the line of its bead and covers it up to 15 mm before its end; | Glue (DO 7) is on twice; meanwhile the TCP stays within 0.5 mm of the line (-625, -300, 313) to (-625, -115, 313) and the line (-625, 100, 313) to (-625, 285, 313), each stretch covers its line end to end (within 4 mm) | normal | bead 2 5 mm off in X |
| 6 | while Glue is on, the nozzle moves at the bead speed within 10 %; | while Glue (DO 7) is on, the TCP moves at 90 to 110 mm/s | normal | bead 2 at 5 m/min |
| 7 | while Glue is on, the gun stays within 2° of vertical; | while Glue (DO 7) is on, the tool axis is within 2 deg of (0, 0, -1) | normal |  |
| 8 | the gun, apart from the nozzle's last 30 mm, never touches a fixed object and stays inside the fence. | at every sample of the run the tool body (radius 30 mm, its last 30 mm free) is outside every fixed object and inside the fence | normal |  |
| 9 | In that run the cycle - from RUN at HOME to the end of the program - is at most 85 % of twice D3_START's, timed the same way in the same cell. | the cycle of the normal run, from RUN to the end, is at most 1.7 x the start program's, which the grader runs and times in the same cell | normal |  |
| 10 | `D3_START.hexaprogram` is unchanged in the library. | the start program in the controller's library is byte for byte the original | the saved file |  |
| 11 | The program is saved on the controller as `D3_TWO.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file |  |


## D4_FIX_BEAD

**Dispensing: correct a colleague's bead program.** Dispensing, level 4; the agent has 60 minutes. Scenarios:

- *normal*: the cell as the sheet describes it

| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs that fail it |
| ---: | :--- | :--- | :--- | :--- |
| 1 | CHECK shows no error (notices are allowed). | CHECK, run by the grader in the editor, shows no error | the editor |  |
| 2 | In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run: | the program runs to its end READY with the robot at HOME (within 0.05 deg per axis) | normal |  |
| 3 | Glue goes on once, at Bead start, and off once, 15 mm before Bead end, each within 2 mm; | each time Glue (DO 7) goes on, the TCP is within 2 mm of Bead start<br>each time Glue (DO 7) goes off, the TCP is within 2 mm of (-625, 185, 313) | normal |  |
| 4 | where Glue goes on and where it goes off, the nozzle moves at 90 % of the bead speed or more; | each time Glue (DO 7) goes on, the TCP moves at 90 mm/s or more<br>each time Glue (DO 7) goes off, the TCP moves at 90 mm/s or more | normal |  |
| 5 | while Glue is on, the nozzle tip stays within 0.5 mm of the line from Bead start to Bead end and covers it up to the point 15 mm before Bead end; | Glue (DO 7) is on once; meanwhile the TCP stays within 0.5 mm of the line (-625, -200, 313) to (-625, 185, 313), each stretch covers its line end to end (within 4 mm) | normal |  |
| 6 | while Glue is on, the nozzle moves at the bead speed within 10 %; | while Glue (DO 7) is on, the TCP moves at 90 to 110 mm/s | normal |  |
| 7 | while Glue is on, the gun stays within 2° of vertical; | while Glue (DO 7) is on, the tool axis is within 2 deg of (0, 0, -1) | normal |  |
| 8 | the gun, apart from the nozzle's last 30 mm, never touches a fixed object and stays inside the fence. | at every sample of the run the tool body (radius 30 mm, its last 30 mm free) is outside every fixed object and inside the fence | normal |  |
| 9 | `D4_START.hexaprogram` is unchanged in the library. | the start program in the controller's library is byte for byte the original | the saved file |  |
| 10 | The program is saved on the controller as `D4_BEAD.hexaprogram`, built in the program editor. | the program file is there, the controller's log has it saved from the editor, and the file has not changed since | the saved file |  |

Must fail at least one criterion: the start program saved unchanged.

