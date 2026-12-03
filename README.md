# Eman

> **Eman** is a fully local, offline-first desktop companion robot project focused on natural interaction, memory, voice, vision, emotions, task assistance, and a responsive animated face.

Eman is designed to behave like a real personal companion rather than a simple chatbot. The system combines a local AI model with local memory, local speech processing, local vision, an emotion/state system, task management, hardware abstraction, and a custom PNG-based face animation engine.

**Core principle:** Eman must remain useful without an internet connection. Core AI, memory, voice, vision, face animation, task management, and hardware control must not depend on cloud APIs.

---

## Project Status

This repository is the **source of truth** for the Eman project.

The project is currently in the **architecture/foundation stage**. Hardware and final face assets are being prepared separately, while the software architecture is being built so that components can be developed and tested independently.

The repository intentionally starts with documentation and architecture rather than pretending that hardware or AI models already exist.

---

## What Is Eman?

Eman is a physical desktop robot with:

- Natural human-like conversation
- Local AI reasoning and conversation
- Short-term and long-term memory
- Learning from repeated interactions
- User profiles and personalization
- Emotion and mood states
- Persian voice interaction
- Speech-to-text and text-to-speech
- Face detection and recognition
- Voice/person recognition
- Attention and gaze tracking
- Sitting/break detection
- Timers and reminders
- Task assistance
- Safety-aware behavior
- A custom animated face displayed on a smartwatch-sized screen
- Hardware and sensor integration
- Offline-first operation
- Graceful degradation when a component is unavailable

The goal is not to make Eman look like a generic AI assistant. The goal is to create a coherent character whose software, face, voice, memory, behavior, and hardware work together.

---

# Design Philosophy

## 1. Local First

Eman's core functionality must work without the internet.

No critical feature should require:

- OpenAI API
- Anthropic API
- Google Cloud AI
- Cloud speech recognition
- Cloud TTS
- Cloud databases
- Cloud memory
- Remote inference servers

Optional external tools may exist in the future, but they must never be required for the core system.

If an external dependency is ever added, the system must have a documented offline fallback or clearly mark that feature as optional.

---

## 2. Modular Architecture

Eman must not become one giant Python file.

Each subsystem should have a clear responsibility and communicate through stable interfaces.

High-level architecture:

```
                    ┌─────────────────────┐
                    │       USER          │
                    └──────────┬──────────┘
                               │
                 ┌─────────────┴─────────────┐
                 │                           │
             Camera                       Voice
                 │                           │
              Vision                         │
                 │                          STT
                 └─────────────┬─────────────┘
                               │
                         Conversation
                               │
                         Local AI Model
                               │
                  ┌────────────┼────────────┐
                  │            │            │
               Memory       Emotion       Tools
                  │            │            │
                  └────────────┼────────────┘
                               │
                         Event Bus / State
                               │
              ┌────────────────┼────────────────┐
              │                │                │
          Face Engine        TTS            Tasks
              │                │                │
           Display          Speaker       Reminders
```

The AI must not directly control physical hardware.

Correct path:

```
AI
 ↓
Intent / Tool Call
 ↓
Service Layer
 ↓
Hardware Abstraction
 ↓
Physical Hardware
```

---

# Hardware Target

The current planned software target is designed around hardware in approximately this class:

| Component | Target |
|---|---|
| CPU | Intel Core i5-13400 |
| GPU | NVIDIA RTX 4060 8 GB |
| RAM | 32 GB DDR5 |
| Main Storage | 1 TB NVMe SSD |
| Secondary Storage | 500 GB HDD |
| Cameras | Galaxy S24 front cameras |
| Face Display | Smartwatch screen |
| Body | 3D-printed |
| Main Board | Custom/project motherboard |
| Controller | Existing 3D processor/controller |

The architecture must not hard-code these exact components. Hardware drivers must be replaceable so Eman can support future upgrades.

---

# Local AI

The AI layer is designed for a replaceable local LLM.

The current target range is approximately **14B–20B parameters**, with **Qwen3 14B** as the initial practical target unless benchmarking proves another local model is more suitable.

The application must use a **Model Manager** rather than hard-coding one model throughout the project.

The Model Manager should be able to:

- Load a local model
- Unload a model
- Report model status
- Select a model from configuration
- Detect available GPU/CPU resources
- Handle model loading failures
- Allow future model replacement
- Keep the rest of Eman independent from the model implementation

The LLM is responsible for language, reasoning, conversation, intent generation, and high-level decisions.

It is **not** responsible for directly manipulating hardware.

---

# Face System

## Important: Face Reference Images

The face-reference images supplied with the project are **samples of Eman's actual face design**.

They are not generic inspiration.

They define the intended visual identity of Eman.

The final facial artwork will be supplied by the project owner as PNG assets.

The software must:

- Use the supplied artwork
- Preserve the visual identity
- Animate the PNG assets
- Avoid redesigning the face
- Avoid generating replacement facial artwork
- Avoid changing the intended proportions/style
- Avoid introducing an unrelated visual style

Eman does **not** need a generative image model to create its face.

The user creates the artwork.

The software creates the movement.

### Example face layers

```
Face
├── Eyes
├── Pupils
├── Eyebrows
├── Eyelids
├── Mouth
├── Effects
└── Optional overlays
```

The exact asset structure can evolve as the final PNG package is provided.

### Face animation goals

The Face Engine should support:

- Natural blinking
- Looking around
- Gaze tracking
- Smooth pupil movement
- Eyebrow movement
- Eyelid movement
- Mouth animation
- Lip synchronization
- Listening animation
- Thinking animation
- Speaking animation
- Idle micro-movements
- Emotion transitions
- Smooth expression transitions
- Interpolation/easing
- Spring-like motion where appropriate
- Avoidance of sudden expression swaps

The target feeling is responsive and alive, inspired by the responsiveness of companion robots such as EMO, while remaining an original implementation and identity.

---

# Emotion Architecture

The AI should not directly manipulate PNG files.

Instead:

```
User Interaction
      ↓
Local AI
      ↓
Emotion State
      ↓
Emotion Engine
      ↓
Expression Manager
      ↓
Face Animation Engine
      ↓
PNG Face Layers
      ↓
Display
```

The emotion system should support states such as:

- Happy
- Calm
- Curious
- Excited
- Sad
- Worried
- Angry
- Surprised
- Confused
- Thinking
- Listening
- Speaking
- Sleepy
- Neutral

The exact emotion set should remain data-driven and configurable.

Emotion is not just a visual effect. It can influence:

- Voice style
- Response timing
- Facial expression
- Idle behavior
- Interaction style
- Attention behavior
- Task behavior

---

# Voice System

Target pipeline:

```
Microphone
 ↓
Audio Processing
 ↓
VAD
 ↓
Local Persian STT
 ↓
Conversation Manager
 ↓
Local LLM
 ↓
Local Persian TTS
 ↓
Speaker
```

The voice system should support:

- Persian speech recognition
- Persian speech synthesis
- Voice activity detection
- Interruption while Eman is speaking
- Adjustable speech speed
- Adjustable volume
- Multiple speakers/users
- Voice profile support
- Lip-sync timing
- Audio error recovery

STT and TTS must be replaceable through adapters.

---

# Vision System

Eman should use local computer vision where possible.

Planned capabilities:

- Face detection
- Face recognition
- Face tracking
- Person detection
- Pose estimation
- Attention estimation
- Gaze estimation
- User identification
- Sitting detection
- Camera health monitoring

Biometric data must remain local and should be deletable by the user.

---

# Memory

Eman should have multiple levels of memory.

### Short-term memory

Used for:

- Current conversation
- Recent context
- Current task
- Current emotional state
- Temporary interaction state

### Long-term memory

Used for:

- User preferences
- Important facts
- Repeated behavior
- Useful personal context
- Persistent settings
- Interaction history where appropriate

### Semantic memory

Used for retrieving relevant information from previous interactions.

All memory should remain local.

A local database such as SQLite is the baseline storage layer.

Memory must have explicit management, cleanup, privacy, and deletion mechanisms.

---

# Users

Eman should support local user profiles.

A profile may contain:

- Name
- Preferences
- Permissions
- Face embedding
- Voice profile
- Interaction preferences
- Memory references

Sensitive biometric data must not be uploaded to a remote service.

The user must be able to remove stored biometric information.

---

# Tasks, Timers and Reminders

Task management must be independent of the LLM.

Eman should be able to:

- Create timers
- Create reminders
- Track tasks
- Notify the user
- Persist scheduled tasks
- Restore tasks after restart
- Handle recurring tasks where supported

Example:

```
"Remind me in 30 minutes"
        ↓
Intent Parser
        ↓
Task Manager
        ↓
Persistent Scheduler
        ↓
Reminder Event
        ↓
Notification / Voice / Face
```

The LLM should not be required to stay running just to keep a timer alive.

---

# Sitting / Break Detection

Eman should monitor prolonged sitting when the required vision hardware is available.

Default behavior:

- Detect approximately 30 minutes of continuous sitting
- Give a friendly break reminder
- Avoid repeated spam
- Make the interval configurable
- Allow the user to disable or modify the feature

This system should operate independently from the conversation model.

---

# Safety System

Safety must be implemented as a separate subsystem.

It must not depend exclusively on the LLM's personality prompt.

The safety layer should be able to recognize concerning interaction patterns, prioritize safety-oriented responses, and encourage the user to seek help from a trusted person or appropriate professional support when necessary.

Safety behavior must override normal personality behavior when required.

The safety system should be:

- Local
- Modular
- Testable
- Auditable
- Configurable
- Separate from normal conversation logic

---

# Hardware Safety

Eman has a touch-sensitive light/indicator on the right side.

Planned behavior:

- Normal state: indicator shows system/battery status
- Continuous touch for approximately 5 seconds: initiate safe manual shutdown
- Save important state before shutdown
- Stop active services safely
- Stop hardware output safely
- Prevent accidental shutdown from a short touch

The exact electrical interface must be implemented through a hardware abstraction layer.

---

# Software Architecture

Suggested project structure:

```
EMAN/
├── main.py
├── README.md
├── PROJECT_STATUS.txt
│
├── assets/
│   ├── faces/
│   ├── face_components/
│   ├── sounds/
│   ├── icons/
│   ├── fonts/
│   ├── animations/
│   └── themes/
│
├── core/
│   ├── eman.py
│   ├── application.py
│   ├── state.py
│   ├── event_bus.py
│   ├── event_types.py
│   ├── lifecycle.py
│   ├── scheduler.py
│   ├── logger.py
│   ├── exceptions.py
│   ├── constants.py
│   └── dependency_container.py
│
├── ai/
│   ├── engine/
│   ├── models/
│   ├── conversation/
│   ├── personality/
│   ├── reasoning/
│   ├── tools/
│   └── prompts/
│
├── memory/
│   ├── memory_manager.py
│   ├── memory_types.py
│   ├── memory_writer.py
│   ├── memory_reader.py
│   ├── memory_search.py
│   ├── memory_cleanup.py
│   ├── short_term/
│   ├── long_term/
│   ├── semantic/
│   ├── database/
│   └── security/
│
├── voice/
│   ├── voice_manager.py
│   ├── input/
│   ├── stt/
│   ├── tts/
│   ├── speech/
│   └── audio/
│
├── vision/
│   ├── vision_manager.py
│   ├── camera_manager.py
│   ├── frame_processor.py
│   ├── frame_buffer.py
│   ├── face/
│   ├── person/
│   ├── pose/
│   ├── sitting/
│   ├── attention/
│   └── processing/
│
├── emotion/
│
├── face_engine/
│   ├── face_engine.py
│   ├── face_state.py
│   ├── face_manager.py
│   ├── renderer/
│   ├── components/
│   ├── animation/
│   ├── expressions/
│   ├── transitions/
│   ├── lip_sync/
│   ├── idle/
│   └── qml/
│
├── hardware/
│   ├── hardware_manager.py
│   ├── device_registry.py
│   ├── camera/
│   ├── display/
│   ├── microphone/
│   ├── speaker/
│   ├── touch/
│   ├── battery/
│   ├── sensors/
│   └── motherboard/
│
├── tasks/
│   ├── task_manager.py
│   ├── task.py
│   ├── scheduler.py
│   ├── timers/
│   ├── reminders/
│   └── notifications/
│
├── safety/
├── users/
├── personality/
├── ui/
├── services/
├── data/
├── models/
├── config/
├── plugins/
├── communication/
├── security/
├── offline/
├── diagnostics/
├── startup/
├── tests/
└── scripts/
```

This structure is a target architecture, not permission to create hundreds of empty files. Modules should be created when they have a real responsibility.

---

# Event Bus

The Event Bus is a central architectural component.

Subsystems should avoid unnecessary direct dependencies on each other.

Example:

```
Vision
  ↓
EVENT: USER_RECOGNIZED
  ↓
Event Bus
  ├── Memory
  ├── Emotion
  ├── Conversation
  └── UI
```

Another example:

```
AI
 ↓
EVENT: SPEAK_REQUESTED
 ↓
Event Bus
 ├── TTS
 └── Face Engine
```

This makes components easier to test, replace, and develop independently.

---

# Central State

A central application state should contain information such as:

- Current user
- Current emotion
- Conversation state
- Listening state
- Speaking state
- Thinking state
- Vision state
- Voice state
- Hardware state
- Active tasks
- Battery state
- Face state
- Safety state

State should be explicit and observable rather than hidden inside unrelated modules.

---

# Technology Direction

The initial technology direction is:

| Area | Technology |
|---|---|
| Core orchestration | Python |
| AI orchestration | Python |
| Local LLM | Local inference runtime |
| ML acceleration | PyTorch / CUDA where appropriate |
| Face rendering | C++ / Qt/QML where performance requires it |
| UI | Qt/QML |
| Database | SQLite |
| Vision | Local computer-vision stack |
| STT | Local model |
| TTS | Local model |
| Hardware | Python adapters + native drivers where required |

The exact libraries should be selected based on compatibility, performance, licensing, offline support, and maintainability rather than convenience alone.

---

# Project CC — Multi-Claude Collaboration

## What is Project CC?

**Project CC** is the collaboration workflow used when multiple Claude accounts work on the same Eman project.

The purpose is simple:

> If one Claude account runs out of tokens, another Claude account must be able to open the repository and continue the project without guessing what happened.

GitHub is the source of truth for the code.

A persistent file named:

```
PROJECT_STATUS.txt
```

is the source of truth for the handoff state between Claude sessions/accounts.

---

## Mandatory Project CC Rule

Every Claude session working on Eman must:

1. Read `PROJECT_STATUS.txt` before making changes.
2. Inspect the actual GitHub repository.
3. Compare the status file with the real repository state.
4. Correct the status file if it is outdated.
5. Work only on the current task/phase unless a dependency requires otherwise.
6. Record what was completed.
7. Record what is currently in progress.
8. Record what still needs to be done.
9. Record blockers and known bugs.
10. Record important architectural decisions.
11. Record files created/modified.
12. Record the latest commit.
13. Write clear instructions for the next Claude session.
14. Commit meaningful changes to GitHub.

Do not rely on conversation history as the project handoff mechanism.

The repository must contain enough information for a new Claude account to continue.

---

# PROJECT_STATUS.txt Format

The status file should contain at least:

```
PROJECT: Eman

CURRENT PHASE:
CURRENT TASK:
OVERALL PROGRESS:

COMPLETED:
- ...

IN PROGRESS:
- ...

NEXT TASKS:
1. ...
2. ...
3. ...

BLOCKED:
- ...

IMPORTANT DECISIONS:
- ...

FILES CREATED:
- ...

FILES MODIFIED:
- ...

FILES STILL NEEDED:
- ...

KNOWN BUGS:
- ...

HARDWARE STATUS:
- ...

AI STATUS:
- ...

VOICE STATUS:
- ...

VISION STATUS:
- ...

FACE ENGINE STATUS:
- ...

EMOTION STATUS:
- ...

MEMORY STATUS:
- ...

TASK SYSTEM STATUS:
- ...

SAFETY STATUS:
- ...

LAST ACTION:
...

LAST COMMIT:
...

NEXT CLAUDE INSTRUCTION:
...
```

The file should describe reality, not intended work.

Never mark something as complete if it only exists as a placeholder.

---

# Claude Development Rules

Claude working on this repository must follow these rules.

### Before coding

- Read `PROJECT_STATUS.txt`
- Inspect the repository
- Inspect relevant existing modules
- Read relevant documentation
- Identify the current phase
- Avoid rewriting working code unnecessarily

### While coding

- Keep modules focused
- Prefer interfaces/adapters over hard-coded implementations
- Avoid monolithic files
- Do not silently introduce cloud dependencies
- Do not hard-code hardware-specific behavior into unrelated modules
- Do not let the LLM directly control hardware
- Do not generate replacement face artwork
- Do not delete existing work without a reason
- Do not fake functionality

### After coding

- Run appropriate tests/checks
- Inspect the resulting repository state
- Update `PROJECT_STATUS.txt`
- Record known limitations
- Commit the work
- Leave clear instructions for the next Claude account

---

# No Fake Implementations

Do not use fake implementations merely to make the project appear complete.

Avoid patterns such as:

```pass
```

or fake return values such as:

```return True
```

when the feature is not actually implemented.

If a dependency is unavailable, create a proper abstraction and document the blocker.

Example:

```
Hardware Interface
       ↓
Real Driver
       OR
Documented Development Stub
```

A development stub must be explicitly identified as a stub and must not pretend to be production functionality.

---

# Development Phases

The expected development sequence is:

### Phase 1 — Foundation
- Repository structure
- Configuration
- Logging
- Event Bus
- Central state
- Dependency management
- Startup lifecycle
- Diagnostics

### Phase 2 — Hardware
- Device registry
- Camera
- Display
- Microphone
- Speaker
- Touch
- Battery
- Sensors

### Phase 3 — Face Engine
- PNG asset system
- Layer management
- Renderer
- Expressions
- Transitions
- Animation
- Idle behavior
- Lip sync

### Phase 4 — Voice
- Audio input
- VAD
- Persian STT
- TTS
- Interruption handling

### Phase 5 — AI
- Model Manager
- Local model
- Conversation manager
- Tool system
- Personality

### Phase 6 — Memory
- Short-term memory
- Long-term memory
- Semantic retrieval
- SQLite storage
- Cleanup/security

### Phase 7 — Vision
- Face detection
- Recognition
- Tracking
- Pose
- Attention
- Sitting detection

### Phase 8 — Emotion
- Emotion state
- Context-aware emotion
- Expression mapping
- Voice/emotion coordination

### Phase 9 — Tasks
- Timers
- Reminders
- Notifications
- Persistent scheduler

### Phase 10 — Safety
- Safety monitoring
- Safety response layer
- Override behavior
- Local logging where appropriate

### Phase 11 — Integration
- Full voice loop
- Vision + user profiles
- AI + memory
- Emotion + face
- Tasks + notifications
- Hardware integration

### Phase 12 — Optimization
- GPU acceleration
- CPU usage
- RAM usage
- Latency
- Startup time
- Thermal behavior
- Graceful degradation

---

# Performance Requirements

Eman is intended to feel responsive.

Performance priorities include:

1. Low interaction latency
2. Smooth face animation
3. Fast voice response
4. Efficient GPU usage
5. Controlled RAM usage
6. Fast startup
7. Stable long-running sessions
8. Graceful degradation

Heavy workloads should not block the face/UI thread.

For example:

```
AI inference
Vision inference
Memory search
Audio processing
        ↓
Background workers
        ↓
Events / state updates
        ↓
UI / Face Engine
```

The face must remain responsive even while the AI is thinking.

---

# Privacy

Eman is designed as a local companion.

Default privacy principles:

- Conversations stay local
- Memory stays local
- Face data stays local
- Voice profiles stay local
- User settings stay local
- No telemetry by default
- No hidden cloud requests
- No secret API keys
- No uploading biometric data

If optional telemetry is ever introduced, it must be explicit, documented, and disabled by default.

---

# Testing

Tests should eventually cover:

- Event Bus
- State management
- Memory
- User profiles
- Model Manager
- Tool permissions
- Voice pipeline
- Face animation
- Emotion mapping
- Task scheduler
- Reminder persistence
- Hardware abstractions
- Safety layer
- Startup/shutdown
- Error recovery

Hardware-dependent tests should have clearly separated hardware integration tests.

---

# Documentation

Important documentation should eventually include:

```
docs/
├── architecture.md
├── development.md
├── hardware.md
├── ai.md
├── memory.md
├── voice.md
├── vision.md
├── face-engine.md
├── emotion.md
├── safety.md
├── project-cc.md
└── troubleshooting.md
```

The README is the high-level entry point.

Detailed implementation decisions should live in the appropriate documentation files.

---

# Repository Rules

GitHub is the project source of truth.

Use clear commits such as:

```
feat: add local model manager
feat: implement face animation layers
fix: prevent duplicate reminder events
refactor: isolate hardware adapters
docs: update Project CC handoff
test: add event bus coverage
```

Avoid meaningless commits such as:

```
update
fix
stuff
changes
test
```

Branches should be used for substantial features or risky changes.

---

# Current Repository Philosophy

This repository is intentionally designed to be understandable by both humans and AI coding agents.

A new developer or Claude account should be able to:

1. Open the repository
2. Read this README
3. Read `PROJECT_STATUS.txt`
4. Inspect the code
5. Understand the architecture
6. Determine the current task
7. Continue development safely

That is a core requirement of Eman, not an optional convenience.

---

# First Development Task

The first implementation pass should:

1. Inspect the repository
2. Establish the base architecture
3. Create the Event Bus
4. Create central application state
5. Create configuration management
6. Create logging
7. Create lifecycle/startup foundations
8. Create diagnostics foundations
9. Create `PROJECT_STATUS.txt`
10. Add initial documentation
11. Commit the work
12. Update `PROJECT_STATUS.txt`

Do not attempt to claim that the full robot is already implemented.

Build the system incrementally and verify each layer.

---

# License

License will be decided by the project owner before public redistribution.

---

## Eman

**Local. Personal. Modular. Alive.**

The long-term objective is to build a desktop robot that feels like a coherent companion: it can see, hear, remember, speak, react, express emotion, help with tasks, and interact with its physical environment — while keeping its core intelligence and personal data under the user's control.
