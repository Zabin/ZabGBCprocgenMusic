# Research notes

Background reading on Game Boy Color hardware, generative music and the toolchain, with sources.
These were written while the first engine was being built, so remarks about "the shipped engine"
or identifiers such as `IP-0004` and `BL-0102` refer to code and process documents that no longer
exist. The hardware facts and music references stand on their own. For how the ROM works today, see
[DESIGN.md](../DESIGN.md).

## Hardware

- [R101 — SM83 Instruction Set & Cycle Costs](R101-sm83-instruction-set-and-cycle-costs.md)
- [R102 — PPU Modes, VBlank & VRAM/OAM Access Timing](R102-ppu-modes-and-vram-oam-access-timing.md)
- [R103 — LCDC/STAT Registers](R103-lcdc-and-stat-registers.md)
- [R104 — CGB Palette System (BCPS/BCPD, RGB15)](R104-cgb-palette-system.md)
- [R105 — OAM, Sprites & OAM DMA](R105-oam-sprites-and-dma.md)
- [R106 — MBC / SRAM](R106-mbc-and-sram.md)
- [R107 — Joypad Register & Dual-Read Settling](R107-joypad-input.md)
- [R108 — APU Channels & Register Map](R108-apu-sound-channels.md)
- [R109 — Cartridge Header, Checksums & Boot Requirements](R109-cartridge-header.md)
- [R110 — Interrupt Model & ISR Conventions](R110-interrupts-and-timing.md)
- [R111 — APU Hardware Quirks & DMG vs. CGB Audio Differences](R111-apu-hardware-quirks.md)
- [R112 — GBC Hardware Architecture Overview / Memory Map & Banking](R112-gbc-memory-map-overview.md)
- [R113 — Frame Sequencer: Envelope, Length Counter & Sweep Timing](R113-frame-sequencer-envelope-length-sweep.md)
- [R114 — Wave Channel Programming](R114-wave-channel-programming.md)
- [R115 — Noise Channel Implementation](R115-noise-channel-implementation.md)

## Music and visuals

- [R201 — Algorithmic Composition Techniques for Chiptune](R201-algorithmic-composition-techniques.md)
- [R202 — Rhythm & Tempo Generation](R202-rhythm-tempo-generation.md)
- [R203 — Voice-Leading & Density Control Across a Fixed Small Channel Count](R203-voice-leading-density-control.md)
- [R204 — "Bad Zone" Detection Heuristics](R204-bad-zone-detection-heuristics.md)
- [R205 — Generative Visualizer Conventions](R205-generative-visualizer-conventions.md)
- [R206 — Button-to-Musical-Parameter Mapping Conventions](R206-button-parameter-mapping-conventions.md)
- [R207 — GB-Era Chiptune Composition & Channel-Usage Idioms](R207-gb-chiptune-channel-idioms.md)
- [R208 — Palette & Color Design Under CGB Constraints for a Non-Game Display](R208-palette-and-color-design-under-cgb-constraints.md)
- [R209 — Game Boy Music Driver Survey](R209-gb-music-driver-survey.md)
- [R210 — Tracker Music Formats, Sequencing Techniques & Real-Time Synthesis on GB](R210-tracker-formats-sequencing.md)
- [R211 — Melody, Bass, Chord & Percussion Generation Techniques](R211-melodic-harmonic-generation-techniques.md)
- [R212 — Musical Form, Tension/Release & Macro-Level Parameters](R212-form-tension-and-macro-musical-parameters.md)
- [R213 — PRNGs, Seed Management & Deterministic Generation](R213-prng-seed-management.md)
- [R214 — Rule-Based, Grammar, L-System & Cellular-Automata Generation Survey](R214-grammar-and-cellular-generation-survey.md)
- [R215 — Genetic Algorithms, Constraint Solving, State Machines & Event Scheduling (Survey)](R215-constraint-and-scheduling-survey.md)
- [R216 — Sound Design Techniques: Timbre, Arpeggio, Vibrato, Portamento & Percussion Synthesis](R216-sound-design-techniques.md)
- [R217 — UX Conventions for Generative Instruments (Seed Entry, Presets, Playback Controls)](R217-ux-conventions-for-generative-instruments.md)
- [R218 — Algorithmic/Generative Music & Procedural Generation: Inspiration Survey](R218-inspiration-and-history-survey.md)
- [R219 — Genre Feasibility on 4-Channel GBC PSG](R219-genre-feasibility-on-4-channel-gbc-psg.md)
- [R220 — Style Evolution, Blending & Song-Form Structure](R220-style-evolution-and-song-form-structure.md)
- [R221 — Emotional/Energy Parameter Mapping](R221-emotional-energy-parameter-mapping.md)
- [R222 — Visual Evolution Conventions](R222-visual-evolution-conventions.md)
- [R223 — Audio-Visual Synchronization Conventions](R223-audio-visual-synchronization.md)
- [R224 — Listening-Evaluation Methodology: Structured, Per-Parameter Critique Elicitation](R224-listening-evaluation-methodology.md)
- [R225 — Harmonic Coordination: A Shared Chord Context Across Independent Voices](R225-harmonic-coordination-shared-chord-context.md)

## Tooling and testing

- [R301 — PyBoy Headless API](R301-pyboy-headless-api.md)
- [R302 — Python-Assembler Codegen Patterns](R302-python-assembler-codegen-patterns.md)
- [R303 — 2bpp Tile Encoding & Palette Data Formats](R303-2bpp-tile-encoding.md)
- [R304 — ROM Validation](R304-rom-validation.md)
- [R305 — Emulator-Based Test Design](R305-emulator-test-design.md)
- [R306 — Toolchain Portability](R306-toolchain-portability.md)
- [R307 — Real-Time Audio Engine Architecture Patterns](R307-realtime-audio-engine-architecture.md)
- [R308 — CPU/RAM/ROM Performance Budgeting](R308-performance-budgeting.md)
- [R309 — Emulator Comparison & Debugging Tools](R309-emulator-debugging-tools.md)
- [R310 — Refactoring Practices: Equivalence Proof, Baseline Capture, Doc-Tree Restructuring](R310-refactoring-practices.md)
