#!/usr/bin/env python3
# Copyright (c) 2026 Bhawna Ahirwar | Licensed under the MIT License
"""
Inclusive Classroom PoC: deterministic, zero-dependency accessibility middleware.

This prototype compiles one classroom utterance/event into synchronized,
profile-specific representations for blind, deaf, deafblind, and mute/AAC
learners. It intentionally performs no speech recognition, diagnosis, or ML.
"""

import argparse
import json
import sys
import time
import uuid
from datetime import datetime, timezone

SCHEMA_VERSION = "inclusive.classroom_ir.v1"
PROFILES = ("blind", "deaf", "deafblind", "mute_aac")

# Unicode Braille patterns (U+2800..U+28FF). This is a deterministic,
# uncontracted, Grade-1-style character mapping for this demonstration.
_BRAILLE_LETTERS = {
    "a": "\u2801", "b": "\u2803", "c": "\u2809", "d": "\u2819",
    "e": "\u2811", "f": "\u280b", "g": "\u281b", "h": "\u2813",
    "i": "\u280a", "j": "\u281a", "k": "\u2805", "l": "\u2807",
    "m": "\u280d", "n": "\u281d", "o": "\u2815", "p": "\u280f",
    "q": "\u281f", "r": "\u2817", "s": "\u280e", "t": "\u281e",
    "u": "\u2825", "v": "\u2827", "w": "\u283a", "x": "\u282d",
    "y": "\u283d", "z": "\u2835",
}
_BRAILLE_PUNCTUATION = {
    " ": "\u2800", ",": "\u2802", ";": "\u2806", ":": "\u2812",
    ".": "\u2832", "!": "\u2816", "?": "\u2826", "'": "\u2804",
    "-": "\u2824", "(": "\u2836", ")": "\u2836", "/": "\u280c",
    '"': "\u2810",
}
_NUMBER_SIGN = "\u283c"
_LETTER_SIGN = "\u2830"
_DIGITS = {"1": "a", "2": "b", "3": "c", "4": "d", "5": "e",
           "6": "f", "7": "g", "8": "h", "9": "i", "0": "j"}


def to_braille(text):
    """Convert supported Latin text to deterministic Unicode Braille cells."""
    output = []
    in_number = False
    for char in text:
        lower = char.lower()
        if lower.isdigit():
            if not in_number:
                output.append(_NUMBER_SIGN)
                in_number = True
            output.append(_BRAILLE_LETTERS[_DIGITS[lower]])
        else:
            in_number = False
            if lower in _BRAILLE_LETTERS:
                if char.isupper():
                    output.append("\u2820")  # capital indicator
                output.append(_BRAILLE_LETTERS[lower])
            else:
                output.append(_BRAILLE_PUNCTUATION.get(char, "\u283f"))
    return "".join(output)


def _normalise_pacing(pacing):
    if pacing not in ("slow", "normal", "fast"):
        raise ValueError("pacing must be one of: slow, normal, fast")
    return pacing


def _pacing_metadata(pacing):
    settings = {
        "slow": {"speech_rate_wpm": 90, "visual_dwell_ms": 1800,
                 "haptic_interval_ms": 650,
                 "reason": "Explicit slow pacing request; longer dwell and pulse intervals support processing time."},
        "normal": {"speech_rate_wpm": 130, "visual_dwell_ms": 1100,
                   "haptic_interval_ms": 400,
                   "reason": "Default classroom pacing; balanced dwell and pulse intervals."},
        "fast": {"speech_rate_wpm": 160, "visual_dwell_ms": 700,
                 "haptic_interval_ms": 250,
                 "reason": "Explicit fast pacing request; shorter dwell and pulse intervals."},
    }
    return settings[pacing]


def _haptic_pattern(event_type, pacing):
    interval = _pacing_metadata(pacing)["haptic_interval_ms"]
    if event_type == "urgent_alert":
        return {
            "pattern_id": "urgent_attention_3",
            "pulses": [{"duration_ms": 180, "gap_after_ms": 120},
                       {"duration_ms": 180, "gap_after_ms": 120},
                       {"duration_ms": 360, "gap_after_ms": interval}],
            "semantic": "urgent attention; stop and attend",
        }
    if event_type == "math_prompt":
        return {
            "pattern_id": "math_count_4",
            "pulses": [{"duration_ms": 120, "gap_after_ms": interval}
                       for _ in range(4)],
            "semantic": "four countable pulses; tactile math prompt",
        }
    return {
        "pattern_id": "classroom_message_1",
        "pulses": [{"duration_ms": 220, "gap_after_ms": interval}],
        "semantic": "new classroom message",
    }


def _aac_suggestions(text, event_type):
    """Return three-tap choices; each tap is a discrete, simulator-only event."""
    if event_type == "student_reply":
        choices = [("I understand", "understand"),
                   ("Please help", "help"),
                   ("Please repeat", "repeat")]
    elif event_type == "urgent_alert":
        choices = [("I am safe", "safe"), ("I need help", "help"),
                   ("I am here", "present")]
    else:
        choices = [("Yes", "yes"), ("No", "no"), ("I need help", "help")]
    return [
        {
            "label": label,
            "semantic_token": token,
            "tap_sequence": [
                {"tap": 1, "zone": "left"},
                {"tap": 2, "zone": "centre"},
                {"tap": 3, "zone": "right"},
            ],
            "encoding": "three-tap fixed-position token",
        }
        for label, token in choices
    ]


def _make_profile_output(profile, utterance, event_type, pacing):
    pace = _pacing_metadata(pacing)
    if profile == "blind":
        modalities = ["braille_unicode", "text"]
        payload = {
            "braille_unicode": to_braille(utterance),
            "braille_grade": "uncontracted demonstration mapping",
            "plain_text": utterance,
            "audio_rendering": "not_generated",
        }
        reasons = {
            "modality": "Blind profile routes the utterance to a refreshable-Braille-compatible Unicode representation and retains source text; no physical display or TTS engine is invoked.",
            "pacing": pace["reason"],
            "haptic_pattern": "No haptic pattern selected for this profile; Braille/text is the configured output path.",
        }
    elif profile == "deaf":
        modalities = ["visual_caption", "visual_alert_cue"]
        payload = {
            "caption": utterance,
            "caption_cue": {
                "kind": "high_contrast_caption",
                "position": "top_centre",
                "dwell_ms": pace["visual_dwell_ms"],
                "punctuation_preserved": True,
            },
            "alert_cue": "URGENT" if event_type == "urgent_alert" else None,
        }
        reasons = {
            "modality": "Deaf profile prioritizes a persistent visual caption and a redundant visual alert cue when the event is urgent.",
            "pacing": pace["reason"],
            "haptic_pattern": "No haptic pattern selected; visual captioning is the configured channel.",
        }
    elif profile == "deafblind":
        pattern = _haptic_pattern(event_type, pacing)
        modalities = ["haptic_sequence", "braille_unicode"]
        payload = {
            "haptic_sequence": pattern,
            "braille_unicode": to_braille(utterance),
            "plain_text_for_simulator": utterance,
        }
        reasons = {
            "modality": "Deafblind profile combines a structured tactile pulse cue with a Braille-compatible text representation to avoid relying on audio or vision.",
            "pacing": pace["reason"],
            "haptic_pattern": (
                "Urgent alert uses a distinct three-pulse attention signature."
                if event_type == "urgent_alert" else
                "Math prompt uses four countable pulses." if event_type == "math_prompt" else
                "A single message pulse signals new tactile content."
            ),
        }
    else:  # mute_aac
        modalities = ["aac_three_tap_tokens", "visual_aac_board"]
        payload = {
            "aac_response_tokens": _aac_suggestions(utterance, event_type),
            "board_instruction": "Select a message by entering its three taps in order.",
            "source_text": utterance,
        }
        reasons = {
            "modality": "Mute/AAC profile receives a small fixed-choice AAC board whose options are encoded as three ordered taps; this is an interaction simulation, not speech output.",
            "pacing": pace["reason"],
            "haptic_pattern": "No haptic pattern selected; three-tap AAC token entry is the configured interaction.",
        }
    return {
        "profile": profile,
        "modalities": modalities,
        "payload": payload,
        "pacing": {
            "requested": pacing,
            "speech_rate_wpm_reference": pace["speech_rate_wpm"],
            "visual_dwell_ms": pace["visual_dwell_ms"],
            "haptic_interval_ms": pace["haptic_interval_ms"],
        },
        "explainability_trace": reasons,
    }


def compile_classroom_packet(utterance, event_type="teacher_instruction",
                             pacing="normal", profiles=PROFILES):
    """
    Compile one classroom event into a versioned, synchronized multi-profile IR.

    All requested profiles share one event_id and sequence number. The function
    is deterministic except for event_id/timestamp/latency metadata.
    """
    if not isinstance(utterance, str) or not utterance.strip():
        raise ValueError("utterance must be a non-empty string")
    pacing = _normalise_pacing(pacing)
    allowed_events = ("teacher_instruction", "urgent_alert", "math_prompt",
                      "student_reply", "lesson_event")
    if event_type not in allowed_events:
        raise ValueError("event_type must be one of: " + ", ".join(allowed_events))
    selected = tuple(profiles)
    if not selected or any(profile not in PROFILES for profile in selected):
        raise ValueError("profiles must contain one or more of: " + ", ".join(PROFILES))

    started = time.perf_counter()
    event_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    outputs = {
        profile: _make_profile_output(profile, utterance.strip(), event_type, pacing)
        for profile in selected
    }
    packet = {
        "schema": SCHEMA_VERSION,
        "event": {
            "event_id": event_id,
            "sequence": 1,
            "created_at_utc": created_at,
            "event_type": event_type,
            "source": "teacher_or_student_text",
            "utterance": utterance.strip(),
        },
        "synchronization": {
            "event_id": event_id,
            "sequence": 1,
            "delivery_semantics": "same logical event; profile payloads compiled in one call",
            "profile_count": len(outputs),
        },
        "outputs": outputs,
        "explainability_trace": {
            "policy": "deterministic_profile_rules_v1",
            "summary": "Every output includes profile-level reasons for modality, pacing, and haptic selection.",
            "limitations": [
                "Rules are fixed and do not infer a learner's abilities or preferences.",
                "No model confidence, diagnosis, or adaptive personalization is produced.",
            ],
        },
        "simulator": {
            "mode": "zero_hardware",
            "hardware_required": False,
            "note": "Unicode, caption, pulse, and AAC events are represented as data for PC-based inspection.",
        },
        "metrics": {},
    }
    packet["metrics"]["compiler_ms"] = round(
        (time.perf_counter() - started) * 1000.0, 3)
    return packet


class VirtualClassroomSimulator:
    """Zero-hardware renderer that prints accessible routing as readable text."""

    def __init__(self):
        self.hardware_connected = False

    def render(self, packet):
        print("=== Virtual Classroom Simulator (zero hardware) ===")
        print("Schema:", packet["schema"])
        print("Event:", packet["event"]["event_type"], "|", packet["event"]["utterance"])
        print("Synchronized profiles:", ", ".join(packet["outputs"].keys()))
        for name, output in packet["outputs"].items():
            print("\n[{}]".format(name.upper()))
            payload = output["payload"]
            if name == "blind":
                print("Braille:", payload["braille_unicode"])
                print("Text:  ", payload["plain_text"])
            elif name == "deaf":
                print("Caption:", payload["caption"])
                print("Cue:    ", payload["caption_cue"])
            elif name == "deafblind":
                print("Braille:", payload["braille_unicode"])
                print("Haptic: ", payload["haptic_sequence"])
            else:
                for token in payload["aac_response_tokens"]:
                    print("AAC: {} -> {}".format(token["label"], token["tap_sequence"]))
            print("Why:    ", output["explainability_trace"])
        print("\nCompiler: {} ms".format(packet["metrics"]["compiler_ms"]))
        print("Hardware connected:", self.hardware_connected)


def _demo():
    scenarios = [
        ("Teacher Instruction", "Open chapter 4 and read the first paragraph.",
         "teacher_instruction", "normal"),
        ("Urgent Classroom Alert", "Stop. Please leave the room calmly.",
         "urgent_alert", "slow"),
        ("Deafblind Tactile Math Prompt", "What is 2 plus 2?",
         "math_prompt", "slow"),
        ("Non-verbal AAC Student Reply", "I need help with question 3.",
         "student_reply", "normal"),
    ]
    simulator = VirtualClassroomSimulator()
    for title, utterance, event_type, pacing in scenarios:
        print("\n\n######## {} ########".format(title))
        packet = compile_classroom_packet(utterance, event_type, pacing)
        simulator.render(packet)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Zero-dependency inclusive classroom accessibility compiler.")
    parser.add_argument("--demo", action="store_true",
                        help="run four multi-profile classroom scenarios")
    parser.add_argument("--text", help="teacher/student utterance or lesson event")
    parser.add_argument("--profile", choices=PROFILES,
                        help="emit only this profile (default: all four)")
    parser.add_argument("--pacing", choices=("slow", "normal", "fast"),
                        default="normal", help="deterministic pacing policy")
    parser.add_argument("--event-type", choices=(
        "teacher_instruction", "urgent_alert", "math_prompt",
        "student_reply", "lesson_event"), default="teacher_instruction")
    parser.add_argument("--simulate", action="store_true",
                        help="render a human-readable zero-hardware simulation")
    args = parser.parse_args(argv)

    if args.demo:
        _demo()
        return 0

    text_value = args.text
    if text_value is None and not sys.stdin.isatty():
        text_value = sys.stdin.read().strip()
    if not text_value:
        parser.error("provide --text, pipe text on stdin, or use --demo")

    profiles = (args.profile,) if args.profile else PROFILES
    packet = compile_classroom_packet(
        text_value, event_type=args.event_type, pacing=args.pacing,
        profiles=profiles)
    if args.simulate:
        VirtualClassroomSimulator().render(packet)
    else:
        print(json.dumps(packet, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
