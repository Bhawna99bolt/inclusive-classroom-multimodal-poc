# Inclusive Classroom Accessibility Compiler — Research Companion PoC

**Author:** Bhawna Ahirwar  
**Prototype:** `inclusive_classroom_poc.py`  
**Runtime:** Python 3.8+  
**Dependencies:** Python standard library only (no `pip install`)

## 1. Purpose

This research companion prototype explores a deterministic middleware layer that accepts one classroom utterance or lesson event and compiles it into synchronized representations for four learner profiles:

- **Blind:** Unicode Braille cells plus source text.
- **Deaf:** visual caption and a redundant visual alert cue.
- **Deafblind:** structured haptic pulse sequence plus Unicode Braille.
- **Mute/AAC:** a small AAC choice board with three-tap response tokens.

The central API is `compile_classroom_packet()`. By default, one call routes the same logical event to all four profiles. The versioned output contract is `inclusive.classroom_ir.v1`.

The implementation is deliberately a **deterministic middleware and simulation PoC**. It does not contain a speech recognizer, text-to-speech engine, machine-learning model, clinical assessment, or physical device driver.

## 2. Research motivation and mapping

The design is motivated by the review by Zdravkova, Krasniqi, Dalipi, and Ferati (2022), which surveys communication and learning assistive technologies and discusses AI-enabled opportunities and ethical concerns. The table below maps specific prototype choices to the paper's structure. Page references refer to the published article's PDF pagination.

| Paper location | Research issue / discussion | Prototype response | What this PoC does not claim |
|---|---|---|---|
| **Table 1, PDF p. 5** | Maps affected abilities and communication disorders to assistive technologies, AI techniques, and methods. It illustrates a heterogeneous assistive-technology landscape. | Uses one event envelope and four profile-specific output adapters rather than four unrelated input workflows. | It does not reproduce every disorder, device, AI technique, or algorithm listed in Table 1. |
| **Future AI perspective, PDF p. 10** | Discusses future-facing assistive technology, including integration across needs and the importance of explainable/trustworthy AI. | Provides a unified `compile_classroom_packet()` path and a per-profile `explainability_trace` for modality, pacing, and haptic choices. | The trace explains fixed rules; it is not a model explanation, causal explanation, or evidence of AI interpretability. |
| **Future AI perspective, PDF p. 11** | Raises affordability and access as concerns for advanced assistive technologies. | Includes `VirtualClassroomSimulator`, which represents Braille, caption, haptic, and AAC routing in ordinary terminal output without specialist hardware. | A PC simulation does not replace a Braille display, tactile device, AAC assessment, or accessible classroom infrastructure. |

**Interpretation note:** The article is a narrative review, not a specification for this software. The unified middleware, exact profile set, JSON schema, and three-tap token interaction are research design choices introduced by this PoC; they should not be attributed to the paper as prescribed solutions.

### Reference

Zdravkova, K., Krasniqi, V., Dalipi, F., & Ferati, M. (2022). *Cutting-edge communication and learning assistive technologies for disabled children: An artificial intelligence perspective*. **Frontiers in Artificial Intelligence, 5**, 970430. https://doi.org/10.3389/frai.2022.970430

Open-access article: https://www.frontiersin.org/journals/artificial-intelligence/articles/10.3389/frai.2022.970430/full

## 3. Quick start

Save `inclusive_classroom_poc.py` and run it with Python 3.8 or newer.

### Run all four research scenarios

```bash
python inclusive_classroom_poc.py --demo
```

The demo runs:

1. Teacher Instruction
2. Urgent Classroom Alert
3. Deafblind Tactile Math Prompt
4. Non-verbal AAC Student Reply

Each scenario is routed to all four profiles and rendered by the zero-hardware simulator.

### Compile a single utterance to JSON

```bash
python inclusive_classroom_poc.py --text "Open chapter 4" --profile deafblind --pacing slow
```

This emits a JSON packet for the deafblind profile. Omit `--profile` to compile all four profiles:

```bash
python inclusive_classroom_poc.py --text "Open chapter 4"
```

### Pipe text through stdin

```bash
echo "Please turn to page 12" | python inclusive_classroom_poc.py
```

Choose an event type when the event is more specific than a routine teacher instruction:

```bash
python inclusive_classroom_poc.py \
  --text "Stop and leave the room calmly" \
  --event-type urgent_alert \
  --pacing slow
```

Render a single packet in readable simulator form instead of JSON:

```bash
python inclusive_classroom_poc.py --text "What is 2 plus 2?" \
  --event-type math_prompt --simulate
```

Supported event types: `teacher_instruction`, `urgent_alert`, `math_prompt`, `student_reply`, and `lesson_event`. Supported pacing values: `slow`, `normal`, and `fast`.

## 4. Python API

```python
from inclusive_classroom_poc import (
    compile_classroom_packet,
    VirtualClassroomSimulator,
)

packet = compile_classroom_packet(
    "What is 2 plus 2?",
    event_type="math_prompt",
    pacing="slow",
)

# `packet` contains all four profiles by default.
print(packet["schema"])  # inclusive.classroom_ir.v1
VirtualClassroomSimulator().render(packet)
```

Optional `profiles` can restrict the compiled output:

```python
packet = compile_classroom_packet(
    "Open chapter 4",
    pacing="slow",
    profiles=("blind", "deafblind"),
)
```

## 5. Output contract

Top-level JSON fields:

- `schema`: version identifier, currently `inclusive.classroom_ir.v1`.
- `event`: shared event ID, sequence, timestamp, event type, and source utterance.
- `synchronization`: shared event ID and sequence plus delivery semantics.
- `outputs`: one profile object per selected learner profile.
- `explainability_trace`: deterministic policy identifier and system-level limitations.
- `simulator`: declares zero-hardware simulation mode.
- `metrics.compiler_ms`: measured compilation time in milliseconds for the current call. This is a local runtime measurement, not end-to-end delivery latency.

Each profile output contains `modalities`, `payload`, `pacing`, and `explainability_trace`. The profile-level trace has explicit reasons for:

- modality selection;
- pacing selection; and
- haptic-pattern selection (including why no haptic pattern is selected for profiles that do not use one).

The event ID and sequence number are shared across outputs to represent synchronized compilation. This is not a guarantee of synchronized physical delivery: no devices or network transports are connected.

### Deterministic Braille representation

The blind and deafblind adapters encode supported Latin letters, digits, spaces, and a small punctuation set as Unicode Braille Pattern characters. Capital letters and numbers use simple indicators. Unsupported characters map to a visible fallback cell. This is an educational, uncontracted character mapping—not a complete national Braille standard, contracted Braille translator, or proofread literary transcription.

### Haptic representation

The deafblind adapter emits structured pulse records with `duration_ms` and `gap_after_ms`. The patterns distinguish a routine message, an urgent attention alert, and a four-pulse math prompt. These are abstract simulator events; no tactile actuator is driven.

### AAC representation

The mute/AAC adapter offers three choices, each encoded as exactly three ordered tap events (`left`, `centre`, `right`). The fixed board is illustrative only. Actual AAC vocabulary, symbol systems, access methods, and motor interactions must be selected with the learner and their communication partners.

## 6. Example Output (inclusive.classroom_ir.v1)

The following is a representative, shortened real-shape JSON packet for a single-profile invocation. Runtime-generated `event_id`, timestamp, and `compiler_ms` naturally vary between executions.

```json
{
  "schema": "inclusive.classroom_ir.v1",
  "event": {
    "event_id": "e5c70d3e-54a7-49d0-a0ad-9d13e5b2c6e1",
    "sequence": 1,
    "created_at_utc": "2026-11-29T11:30:00+00:00",
    "event_type": "teacher_instruction",
    "source": "teacher_or_student_text",
    "utterance": "Open chapter 4"
  },
  "synchronization": {
    "event_id": "e5c70d3e-54a7-49d0-a0ad-9d13e5b2c6e1",
    "sequence": 1,
    "delivery_semantics": "same logical event; profile payloads compiled in one call",
    "profile_count": 1
  },
  "outputs": {
    "deafblind": {
      "profile": "deafblind",
      "modalities": ["haptic_sequence", "braille_unicode"],
      "payload": {
        "haptic_sequence": {
          "pattern_id": "classroom_message_1",
          "pulses": [{"duration_ms": 220, "gap_after_ms": 650}],
          "semantic": "new classroom message"
        },
        "braille_unicode": "⠠⠕⠏⠑⠝⠀⠉⠓⠁⠏⠞⠑⠗⠀⠼⠙",
        "plain_text_for_simulator": "Open chapter 4"
      },
      "pacing": {
        "requested": "slow",
        "speech_rate_wpm_reference": 90,
        "visual_dwell_ms": 1800,
        "haptic_interval_ms": 650
      },
      "explainability_trace": {
        "modality": "Deafblind profile combines a structured tactile pulse cue with a Braille-compatible text representation to avoid relying on audio or vision.",
        "pacing": "Explicit slow pacing request; longer dwell and pulse intervals support processing time.",
        "haptic_pattern": "A single message pulse signals new tactile content."
      }
    }
  },
  "explainability_trace": {
    "policy": "deterministic_profile_rules_v1",
    "summary": "Every output includes profile-level reasons for modality, pacing, and haptic selection.",
    "limitations": [
      "Rules are fixed and do not infer a learner's abilities or preferences.",
      "No model confidence, diagnosis, or adaptive personalization is produced."
    ]
  },
  "simulator": {
    "mode": "zero_hardware",
    "hardware_required": false,
    "note": "Unicode, caption, pulse, and AAC events are represented as data for PC-based inspection."
  },
  "metrics": {
    "compiler_ms": 0.2
  }
}
```

The Braille field above illustrates the intended representation. The actual value is generated by `to_braille()` at runtime; measured latency and event metadata vary.

## 7. Architecture

```text
Teacher / student text event
            |
            v
 compile_classroom_packet()
            |
     shared event envelope
       /    |    |     \
      v     v    v      v
    Blind  Deaf Deafblind Mute/AAC
    Braille Caption Haptic+Braille 3-tap tokens
       \     |    |      /
        synchronized JSON IR
                  |
                  v
      VirtualClassroomSimulator
           (no hardware)
```

The compiler separates the common event envelope from profile adapters. This supports future replacement of the deterministic adapters with validated services or device drivers without changing the caller-facing event API.

## 8. Scope, safety, and research caveats

1. **Not a clinical or ML system.** There is no diagnosis, disability classification, speech recognition, prediction, adaptive model, or clinical recommendation.
2. **Profiles are not identities.** `blind`, `deaf`, `deafblind`, and `mute_aac` are demonstration routing labels. Learners may have multiple, changing, or individualized access needs. Do not infer a child's abilities from a profile label.
3. **No real-time device synchronization.** The shared event ID and sequence describe logical grouping in one in-memory compilation. They do not measure network latency, actuator timing, or end-to-end classroom response.
4. **Braille coverage is limited.** The character mapper is a small deterministic demonstration and must not be used as an authoritative transcription system, especially for educational, mathematical, multilingual, or safety-critical content.
5. **Haptics need co-design and validation.** Pulse patterns may be uncomfortable, inaccessible, or ambiguous for some learners. Intensity, location, duration, and semantics require participatory design and individual testing.
6. **AAC must be individualized.** Fixed three-tap choices are not a substitute for a learner's established AAC vocabulary, symbol set, access technique, or communication plan. The learner must retain agency and the ability to reject or correct a selection.
7. **Urgent alerts require real-world safety engineering.** The simulator does not replace audible, visual, tactile, human, or regulatory emergency notification systems.
8. **Privacy.** The prototype processes only the text supplied to it and does not persist it to disk. Avoid entering identifiable student information into demonstrations or research logs.
9. **Latency metric limitations.** `compiler_ms` measures local Python packet-construction time only. It excludes input acquisition, display refresh, Braille translation services, device transport, and human response time.
10. **Accessibility validation.** Terminal rendering varies by font and platform. Validate Unicode Braille and all interaction designs with disabled learners, educators, families, and qualified accessibility practitioners.

The research direction is to evaluate whether a common event model can reduce integration fragmentation while preserving learner-specific control, transparent rules, and affordable experimentation. Any empirical claim requires a separately designed study with informed consent, accessibility review, and appropriate ethics approval.

## 9. Testing and extension ideas

Basic smoke checks:

```bash
python -m py_compile inclusive_classroom_poc.py
python inclusive_classroom_poc.py --demo
python inclusive_classroom_poc.py --text "Open chapter 4" --profile blind
echo "I need help" | python inclusive_classroom_poc.py --event-type student_reply
```

Potential next research steps:

- co-design and usability evaluation with children, caregivers, and specialist educators;
- standards-based Braille translation and multilingual text handling;
- learner-controlled AAC vocabularies and alternative access methods;
- explicit consent, data minimization, and auditable policy configuration;
- real device adapters with measured end-to-end latency and fail-safe behavior;
- comparative evaluation against existing classroom accessibility workflows.

## 10. License

The source file includes the requested copyright notice. Unless otherwise specified by the project owner, distribute the prototype under the MIT License and include the complete MIT license text when packaging or publishing the repository.
