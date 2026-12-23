# Credits

## Drums

Every performance in [`driftune/drummers.py`](../driftune/drummers.py), the drum patterns marked with a file name in [`driftune/styles.py`](../driftune/styles.py), and
several of the fills there are adapted from the **Groove MIDI Dataset** by Google LLC, licensed under
[Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/).

- Dataset: <https://magenta.tensorflow.org/datasets/groove>
- Paper: Jon Gillick, Adam Roberts, Jesse Engel, Douglas Eck and David Bamman, "Learning to Groove
  with Inverse Sequence Transformations", ICML 2019
- Changes: snapped to sixteenth notes and reduced to one drum at a time, with two loudness levels. In
  `styles.py`, hats and ghost notes were also added or thinned out by hand

The plain house and disco beats were checked against
[GrooveSteps Drum Patterns](https://huggingface.co/datasets/Janady07/groovesteps-drum-patterns) (CC0).

## Everything else

Basslines, melody rhythms and shapes, and chord loops were written for Driftune. No MIDI was copied for
them: no openly licensed bass or melody collection for these genres turned up. For Celtic, a sample of
tunes in [IrishMAN](https://huggingface.co/datasets/sander-wood/irishman) was read to learn how reels
move; no tune from it is in the ROM.
