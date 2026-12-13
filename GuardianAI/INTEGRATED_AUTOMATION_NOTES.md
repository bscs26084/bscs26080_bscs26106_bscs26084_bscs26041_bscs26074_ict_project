# GuardianAI Integrated Automation Update

## What's new

- A virtual exit boundary is drawn at the centre of the webcam preview when monitoring is armed.
- OpenCV HOG person detections are sampled by the browser. A lightweight, temporary bounding-box-centre tracker looks for one staged adult volunteer moving left-to-right across the line.
- A possible crossing sets `exit_observed` and sends the event to the existing Decision Tree and safety rules.
- Staff-supplied demo pickup authorization and release confirmation remain required inputs; there is no live school database or guardian verification integration.
- `verify` results stay on the dashboard for human review. `urgent_review` results can send an email only if the operator separately enables **Automatically email staff for urgent crossing events**.
- Automatic crossing emails use the locally configured recipient from `recipient.local.txt` (or `GUARDIANAI_RECIPIENT`) and a three-minute server-side cooldown. The email says a possible demo event needs review; it does not state that a crime occurred and has no image attachment.
- The existing manual SOS button still works and uses the same recipient.
- Snapshot saving remains off by default. When separately enabled, new person detections can save a two-image pair; a manual two-image test button is available as well.
- A staff acknowledgement control records that the displayed event was reviewed in the current dashboard session.

## Classroom demonstration flow

1. Use only consenting adult volunteers in a controlled demonstration space. Do not point the prototype at real children or deploy it at a real school.
2. Start the webcam and enable Person Detection.
3. Tick the adult-demo camera-use confirmation.
4. Select the demo pickup-authorization value and staff release-confirmation state.
5. Arm virtual exit-line monitoring. The staged volunteer walks from left to right across the centre line.
6. Optional: enable automatic snapshot saving and/or automatic email for urgent crossing events.
7. Show the decision output and human review acknowledgement.
8. If HOG misses the person, the **Simulate test crossing** button can test the event-to-decision pipeline. It is explicitly a simulation, not a camera detection.

## Limitations

This is an experimental single-person classroom demo. HOG can miss people or produce false detections. The simple centroid tracker is not suitable for multiple-person scenes, occlusion, complex movement, or real access control. It does not identify people, infer age, recognise faces, infer intent, or prove that an incident took place. All alerts require human verification. The server binds to localhost only. Keep snapshots local and private, and delete demo images when no longer needed.
