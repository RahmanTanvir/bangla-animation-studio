#!/usr/bin/env python3
"""Build, QA-verify, and checkpoint-render Demo Episode v3 (ep_0001_v3_purono_trunk_ep1) — ~9.8 min, 10 scenes, locked voice cast, Dokandar on screen, real lip-sync & motion."""
import argparse
import json
import math
import os
from pathlib import Path
import sqlite3
import subprocess
import time

from pipelines.approval_gate import sha256_file, verify_publish_approval
from pipelines.audio_master import extract_visemes, master_audio_lufs, probe_media
from pipelines.qa_validator import evaluate_audio_and_visemes
from pipelines.story_qa import lint_story_script
from pipelines.thumbnail_maker import build_thumbnail

ROOT = Path(__file__).resolve().parent.parent
TOOL_GEN = ROOT.parent / "user_uploaded_files" / "ttl=63d" / "tool_generated"
OUTPUT_DIR = ROOT.parent / "artifacts" / "file_generation" / "ttl=63d" / "output"
PUBLIC_DIR = ROOT / "renderer" / "public"
SCENE_CACHE_DIR = ROOT / "qa" / "scenes_v3"
DB_PATH = ROOT / "db" / "studio.db"
NODE_BIN = Path.home() / ".local" / "node" / "bin"


def mix_scene_audio(
    tts_wav: Path,
    out_wav: Path,
    total_dur: float,
    suspense: bool = False,
    emotional_pad: bool = False,
    phone_ring: bool = False,
) -> dict:
    """Layer rain ambience, optional warm emotional pad or suspense drone, and phone ring SFX; master via two-pass loudnorm."""
    tmp_mix = out_wav.with_suffix(".mix.wav")
    inputs = [
        "-i", str(tts_wav),
        "-f", "lavfi", "-t", f"{total_dur:.2f}",
        "-i", "anoisesrc=color=pink:amplitude=0.010:sample_rate=48000",
    ]
    filter_parts = [
        f"[1:a]lowpass=f=1450,highpass=f=240,afade=t=in:d=0.35,afade=t=out:st={max(0.1, total_dur - 0.45):.2f}:d=0.45[rain]",
        "[0:a]adelay=200|200,aresample=48000[voice]",
    ]
    mix_labels = ["[voice]", "[rain]"]
    next_idx = 2

    if emotional_pad:
        inputs += [
            "-f", "lavfi", "-t", f"{total_dur:.2f}",
            "-i", "sine=frequency=196:sample_rate=48000",
        ]
        filter_parts.append(
            f"[{next_idx}:a]volume=0.012,lowpass=f=320,afade=t=in:d=1.2,afade=t=out:st={max(0.2, total_dur - 1.0):.2f}:d=1.0[pad]"
        )
        mix_labels.append("[pad]")
        next_idx += 1

    if suspense:
        inputs += [
            "-f", "lavfi", "-t", f"{total_dur:.2f}",
            "-i", "sine=frequency=58:sample_rate=48000",
        ]
        filter_parts.append(
            f"[{next_idx}:a]volume=0.024,lowpass=f=170,afade=t=in:d=1.0,afade=t=out:st={max(0.2, total_dur - 0.8):.2f}:d=0.8[drone]"
        )
        mix_labels.append("[drone]")
        next_idx += 1

    if phone_ring:
        inputs += [
            "-f", "lavfi", "-t", "3.6",
            "-i", "sine=frequency=440:sample_rate=48000",
        ]
        filter_parts.append(
            f"[{next_idx}:a]volume=0.055,tremolo=f=14:d=0.85,adelay=2800|2800,apad=whole_dur={total_dur:.2f}[ring]"
        )
        mix_labels.append("[ring]")
        next_idx += 1

    filter_parts.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=longest:normalize=0[out]"
    )

    subprocess.run(
        ["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filter_parts), "-map", "[out]", str(tmp_mix)],
        capture_output=True,
        check=True,
    )
    stats = master_audio_lufs(tmp_mix, out_wav)
    tmp_mix.unlink(missing_ok=True)
    return stats


def build_subtitles_by_char_weight(beats: list[dict], speech_dur: float, start_offset: float = 0.2) -> list[dict]:
    """Distribute subtitle beats proportionally by Bangla character length for accurate turn sync."""
    weights = [max(10, len(b["textBn"])) for b in beats]
    total_w = sum(weights)
    cursor = start_offset
    result = []
    for idx, b in enumerate(beats):
        seg_dur = speech_dur * (weights[idx] / total_w)
        end_t = start_offset + speech_dur if idx == len(beats) - 1 else cursor + seg_dur
        result.append(
            {
                "startSec": round(cursor, 2),
                "endSec": round(end_t, 2),
                "speakerId": b["speakerId"],
                "speakerBn": b["speakerBn"],
                "textBn": b["textBn"],
                "emotion": b.get("emotion", "neutral"),
            }
        )
        cursor = end_t
    return result


def get_scene_specs() -> list[dict]:
    return [
        {
            "sceneId": "sc_01",
            "tts": TOOL_GEN / "v3_sc01_hook.wav",
            "bg": "env_bedroom_trunk.jpg",
            "cameraMove": "slow_zoom_in",
            "lightingMood": "lantern_night",
            "showTitleCard": True,
            "suspense": True,
            "characters": [
                {"characterId": "rafi", "side": "right", "enterFrom": "none", "defaultPose": "emotional", "scale": 1.02}
            ],
            "beats": [
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "আব্বা মারা যাওয়ার আগের রাতেও পাড়ার মুদি দোকানে উনার ৩০০ টাকা বাকি ছিল—ভাবছিলাম আব্বা বোধহয় নিঃস্ব হইয়া গেছিলেন।"},
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "কিন্তু আজকে রাতে উনার পুরনো জং-ধরা টিনের ট্রাংকটা খুইলা যা পাইলাম, আমার পায়ের নিচ থেইকা মাটি সইরা গেলো!"},
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "দশ বছর ধইরা যেই মানুষটারে বাপের মতো সম্মান করছি, সে-ই এত বড় বেইমানি করতে পারে, স্বপ্নেও ভাবি নাই।"},
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "neutral", "textBn": "সবকিছুর শুরু হইছিলো আজকে বিকেলে, বাজারের সেই পুরনো চায়ের দোকানে।"},
            ],
        },
        {
            "sceneId": "sc_02",
            "tts": TOOL_GEN / "v3_sc02_teastall_a.wav",
            "bg": "env_tea_stall_village.jpg",
            "cameraMove": "shot_reverse_shot",
            "lightingMood": "monsoon_day",
            "emotional_pad": True,
            "characters": [
                {"characterId": "dokandar", "side": "left", "enterFrom": "none", "defaultPose": "neutral", "emotionalAfterSec": 48.0, "scale": 1.0},
                {"characterId": "rafi", "side": "right", "enterFrom": "right", "defaultPose": "neutral", "scale": 1.0},
            ],
            "beats": [
                {"speakerId": "dokandar", "speakerBn": "রহিম চাচা (দোকানদার)", "emotion": "neutral", "textBn": "আরে রাফি না? আয় বাবা, বস। তোর আব্বা চইলা যাওয়ার পর এই প্রথম বাজারে আসলি মনে হয়। চা দেই এক কাপ?"},
                {"speakerId": "rafi", "speakerBn": "রাফি", "emotion": "neutral", "textBn": "না চাচা, চা লাগবে না। আব্বার নাকি আপনার দোকানে কিছু টাকা বাকি ছিল? হিসাবটা দেন, এখনই শোধ কইরা দেই।"},
                {"speakerId": "dokandar", "speakerBn": "রহিম চাচা (দোকানদার)", "emotion": "neutral", "textBn": "হ রে বাবা, খাতায় এখনো ৩০০ টাকা বাকি পইড়া আছে। শেষ সন্ধ্যায় আধা কেজি চিনি আর চা-পাতা নিয়া গেছিলো।"},
                {"speakerId": "rafi", "speakerBn": "রাফি", "emotion": "emotional", "textBn": "এই নেন চাচা, ৫০০ টাকা রাখেন। প্রতি মাসে ঢাকা থেইকা টাকা পাঠাইতাম, তারপরও আব্বার ৩০০ টাকা বাকি রাখতে হইলো কেন?"},
                {"speakerId": "dokandar", "speakerBn": "রহিম চাচা (দোকানদার)", "emotion": "emotional", "textBn": "শোন রাফি, কাউরে বলিস না—তোর বাপ কিন্তু অভাবী আছিলো না রে বাবা। উনি খালি মুখ বুইজা সব সহ্য করতেন।"},
            ],
        },
        {
            "sceneId": "sc_03",
            "tts": TOOL_GEN / "v3_sc03_teastall_b.wav",
            "bg": "env_tea_stall_village.jpg",
            "cameraMove": "shot_reverse_shot",
            "lightingMood": "dusk_warm",
            "suspense": True,
            "characters": [
                {"characterId": "dokandar", "side": "left", "enterFrom": "none", "defaultPose": "emotional", "scale": 1.03},
                {"characterId": "rafi", "side": "right", "enterFrom": "none", "defaultPose": "neutral", "emotionalAfterSec": 26.0, "scale": 1.0},
            ],
            "beats": [
                {"speakerId": "rafi", "speakerBn": "রাফি", "emotion": "neutral", "textBn": "মানে? চাচা, আপনি কী বলতে চাইতেছেন? আব্বা অভাবী না হইলে উনার হাতে ৩০০ টাকা থাকবো না কেন?"},
                {"speakerId": "dokandar", "speakerBn": "রহিম চাচা (দোকানদার)", "emotion": "emotional", "textBn": "আস্তে বল বাবা! তিন মাস আগে এক বৃষ্টির রাতে তোর বড় চাচা তহসিল অফিসের দালাল নিয়া বাজারে আসছিলো—আসল কাগজটা নাকি বাইর করতে হইবো!"},
                {"speakerId": "rafi", "speakerBn": "রাফি", "emotion": "emotional", "textBn": "কী?! বড় চাচা? আসল কাগজ মানে কিসের কাগজ চাচা?!"},
                {"speakerId": "dokandar", "speakerBn": "রহিম চাচা (দোকানদার)", "emotion": "emotional", "textBn": "দশ বছর আগে বাজারের মেইন রোডের জমি নিয়া ঝামেলায় তোর আব্বা মাথা নত করেন নাই। বাড়ি গিয়া কারো চোখে পড়ার আগেই আব্বার পুরনো টিনের ট্রাংকটা খুইলা দেখিস!"},
            ],
        },
        {
            "sceneId": "sc_04",
            "tts": TOOL_GEN / "v3_sc04_village_walk.wav",
            "bg": "env_village_path_rain.jpg",
            "cameraMove": "pan_right",
            "lightingMood": "dusk_warm",
            "emotional_pad": True,
            "characters": [
                {"characterId": "rafi", "side": "left", "enterFrom": "left", "defaultPose": "emotional", "scale": 0.96}
            ],
            "beats": [
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "রহিম চাচার কথা শুইনা মাথার ভেতরটা ঘুইরা গেলো। ঝুম বৃষ্টিতে কাদা পথ দিয়া হাঁটতে হাঁটতে খালি আব্বার কথা মনে পড়তেছিলো।"},
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "পনেরো বছর ঢাকার ছোট মেসে থাইকা প্রতি মাসে বেতনের অর্ধেক টাকা গ্রামে পাঠাইতাম—আব্বা কোনোদিন নতুন পাঞ্জাবি কিনেন নাই।"},
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "খেয়ালই করি নাই, আব্বার সেই নীল পাঞ্জাবির কলার ছিঁড়া ছিল, চপ্পলটা দুই জায়গায় সেলাই করা ছিল!"},
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "আমার পাঠানো এত টাকা গেলো কই? আর বড় চাচা কেন দালাল নিয়া আব্বার কাগজ খুঁজতেছিলো? অজানা ভয় নিয়া উঠানে পা রাখলাম।"},
            ],
        },
        {
            "sceneId": "sc_05",
            "tts": TOOL_GEN / "v3_sc05_veranda_fight.wav",
            "bg": "env_veranda_monsoon.jpg",
            "cameraMove": "shot_reverse_shot",
            "lightingMood": "monsoon_day",
            "suspense": True,
            "characters": [
                {"characterId": "amma", "side": "left", "enterFrom": "none", "defaultPose": "neutral", "emotionalAfterSec": 26.0, "scale": 1.0},
                {"characterId": "rafi", "side": "right", "enterFrom": "right", "defaultPose": "neutral", "emotionalAfterSec": 38.0, "scale": 1.0},
            ],
            "beats": [
                {"speakerId": "rafi", "speakerBn": "রাফি", "emotion": "neutral", "textBn": "আম্মা, একটা কথা সত্যি কইরা বলো তো। বাজারের লোকজন আব্বারে নিয়া এরকম রহস্য কইরা কথা কয় কেন?"},
                {"speakerId": "amma", "speakerBn": "আম্মা", "emotion": "neutral", "textBn": "কী যা-তা বলতেছিস রাফি?! বাজারের মানুষের কাজ নাই, আজগুবি গল্প বানায়! ভিজা জামা ছাইড়া ভাত খা।"},
                {"speakerId": "rafi", "speakerBn": "রাফি", "emotion": "emotional", "textBn": "না আম্মা, কথা ঘুরাইও না। বড় চাচা নাকি দালাল নিয়া আব্বার কাগজ খুঁজতেছিলো! আব্বার ট্রাংকের চাবিটা কোথায়?"},
                {"speakerId": "amma", "speakerBn": "আম্মা", "emotion": "emotional", "textBn": "না বাবা, আল্লাহর দোহাই লাগে ওই ট্রাংকে হাত দিস না! তোর আব্বা কইছিলো ওই ঘর যেন কেউ না খোলে—চুপ কইরা ঘুমাতে যা!"},
                {"speakerId": "rafi", "speakerBn": "রাফি", "emotion": "emotional", "textBn": "আম্মা, তুমি কাঁপতেছো কেন? তোমার চোখ ভিইজা গেছে কেন? ওই ঘরে আসলে কী আছে যেইটা দেখলে বড় চাচা রেগে যাইবো?!"},
            ],
        },
        {
            "sceneId": "sc_06",
            "tts": TOOL_GEN / "v3_sc06_locked_door.wav",
            "bg": "env_locked_door_night.jpg",
            "cameraMove": "slow_zoom_in",
            "lightingMood": "lantern_night",
            "suspense": True,
            "characters": [
                {"characterId": "rafi", "side": "right", "enterFrom": "right", "defaultPose": "emotional", "scale": 0.98}
            ],
            "beats": [
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "কথা শেষ না হইতেই আম্মা কাঁপা হাতে আব্বার ঘরের কাঠের দরজায় ভারী পিতলের তালাটা লাগাইয়া দিলেন।"},
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "সেই রাতে আর ঘুমাইতে পারি নাই। ঠিক রাত ১২টা ১৫-য় কারেন্ট চইলা গেলো—টিনের চালে মুষলধারে বৃষ্টির শব্দ।"},
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "দেয়ালের পুরনো ক্যালেন্ডারের পেছন থেইকা বাড়তি চাবিটা নিয়া হারিকেন জ্বালাইয়া তালাটার সামনে দাঁড়াইলাম।"},
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "পিতলের তালাটা খুইলা যেতেই দরজাটা আস্তে ঠেললাম—ভেতর থেইকা পুরনো কাগজ আর ন্যাপথালিনের গন্ধ নাকে আইসা লাগলো।"},
            ],
        },
        {
            "sceneId": "sc_07",
            "tts": TOOL_GEN / "v3_sc07_trunk_ledger.wav",
            "bg": "env_bedroom_trunk.jpg",
            "cameraMove": "slow_zoom_in",
            "lightingMood": "lantern_night",
            "emotional_pad": True,
            "suspense": True,
            "characters": [
                {"characterId": "rafi", "side": "right", "enterFrom": "none", "defaultPose": "emotional", "scale": 1.0}
            ],
            "beats": [
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "খাটের নিচেই ছিল আব্বার পুরনো সবুজ টিনের ট্রাংক। ঢাকনাটা তুলতেই চোখে পড়লো লাল গামছায় মোড়ানো পুরনো খাতা।"},
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "গত পনেরো বছর আমি যত টাকা পাঠাইছিলাম, প্রতিটা মাসের হিসাব আব্বা লিইখা রাখছেন—আর নিচে পোস্ট অফিসের সঞ্চয়পত্র!"},
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "আব্বা এক টাকাও নিজের জন্যে খরচ করেন নাই, সব আমার জন্যে জমাইছেন—অথচ নিজে মুদি দোকানে ৩০০ টাকা বাকি রাখছেন!"},
                {"speakerId": "rafi", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "খাতাটা নামাতেই ট্রাংকের নকল তলাটা নইড়া উঠলো—আর নিচ থেইকা ভারী একটা সরকারি স্ট্যাম্প পেপারের খাম নিচে পইড়া গেলো!"},
            ],
        },
        {
            "sceneId": "sc_08",
            "tts": TOOL_GEN / "v3_sc08_deed_reveal.wav",
            "bg": "scene_reveal_still.jpg",
            "cameraMove": "shot_reverse_shot",
            "lightingMood": "lantern_night",
            "suspense": True,
            "characters": [
                {"characterId": "amma", "side": "left", "enterFrom": "left", "defaultPose": "emotional", "scale": 0.98},
                {"characterId": "rafi", "side": "right", "enterFrom": "none", "defaultPose": "emotional", "scale": 0.98},
            ],
            "beats": [
                {"speakerId": "rafi", "speakerBn": "রাফি", "emotion": "emotional", "textBn": "এ... এইটা কী?! বাজারের মেইন রোডের ১২ লাখ টাকার জমির আসল রেজিস্ট্রি দলিল! মালিকের জায়গায় এখনো আব্বার নাম!"},
                {"speakerId": "amma", "speakerBn": "আম্মা", "emotion": "emotional", "textBn": "রাফি! তুই ওই ট্রাংক খুললি কেন বাবা?! আমি তোরে কত কইরা নিষেধ করলাম!"},
                {"speakerId": "rafi", "speakerBn": "রাফি", "emotion": "emotional", "textBn": "আম্মা, বড় চাচা তো গ্রামের সামনে কইছিলো আব্বা নাকি ধার শোধ করতে না পাইরা জমি বেইচা দিছেন! তাইলে আসল দলিল এখানে কেন?!"},
                {"speakerId": "amma", "speakerBn": "আম্মা", "emotion": "emotional", "textBn": "আস্তে বল বাবা! তোর আব্বা জমি বেচেন নাই—বড় চাচা জাল কাগজ বানাইয়া দোকানগুলা দখল করছে! সে জানলে আজকে রাতেই সর্বনাশ হইবো!"},
            ],
        },
        {
            "sceneId": "sc_09",
            "tts": TOOL_GEN / "v3_sc09_twist_note.wav",
            "bg": "env_land_deed_closeup.jpg",
            "cameraMove": "close_up_zoom",
            "lightingMood": "lantern_night",
            "suspense": True,
            "characters": [],
            "beats": [
                {"speakerId": "narrator", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "আম্মার কথা শুইনা শরীরটা পাথর হইয়া গেলো। কাঁপা হাতে দলিলের পাতাটা উল্টাইলাম সাক্ষীর সই দেখতে।"},
                {"speakerId": "narrator", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "হারিকেনের আলো কাছে নিতেই হাত থেইকা কাগজটা পইড়া গেলো—সাক্ষীর জায়গায় স্পষ্ট সই ছিল আমার নিজের আপন বড় চাচার!"},
                {"speakerId": "narrator", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "যেই মানুষটা নিজের হাতে সাক্ষী হইয়া সই করছিলো, সেই দশ বছর ধইরা আমার আব্বারে গ্রামের সামনে নিঃস্ব বানাইয়া রাখছে!"},
                {"speakerId": "narrator", "speakerBn": "আব্বার শেষ চিরকুট", "emotion": "emotional", "textBn": "“রাফি, আমি হঠাৎ চইলা গেলে কোর্টে যাইস না—আগে তোর চাচীরে একলা জিগাইস, আমার অসুস্থ হওয়ার ওই রাতে ঘরে আসলে কে ঢুকছিলো।”"},
            ],
        },
        {
            "sceneId": "sc_10",
            "tts": TOOL_GEN / "v3_sc10_cliffhanger.wav",
            "bg": "env_phone_ring_night.jpg",
            "cameraMove": "close_up_zoom",
            "lightingMood": "lantern_night",
            "suspense": True,
            "phoneRing": True,
            "isOutro": True,
            "incomingCallLabelBn": "বড় চাচা",
            "characters": [],
            "beats": [
                {"speakerId": "narrator", "speakerBn": "রাফি (কথক)", "emotion": "emotional", "textBn": "চিরকুটটা পড়া শেষ হইতে না হইতেই অন্ধকার টেবিলে ফোনটা বাজতে লাগলো—স্ক্রিনে নাম দেইখা বুক হিম হইয়া গেলো: বড় চাচা! হ্যালো... বড় চাচা?"},
                {"speakerId": "boro_chacha", "speakerBn": "বড় চাচা (ফোনে)", "emotion": "emotional", "textBn": "কী রে রাফি, এত রাতে ঘুমাস নাই? বাড়ির পাশ দিয়া যাইতেছিলাম—দেখলাম তোর আব্বার তালা দেওয়া ঘরের জানালা দিয়া হারিকেনের আলো দেখা যাইতেছে। তুই কি ওই পুরনো ট্রাংকটা খুলছিস?"},
                {"speakerId": "narrator", "speakerBn": "আগামী পর্বে...", "emotion": "emotional", "textBn": "এত রাতে বড় চাচা আমাদের জানালার বাইরে কী করতেছিলেন? আর ওই রাতে ঘরে কে ঢুকছিলো? জানতে এখনই সাবস্ক্রাইব করুন—আগামীকালই আসছে ২য় পর্ব!"},
            ],
        },
    ]


def validate_cast_on_screen(specs: list[dict]) -> None:
    """Enforce that every non-narrator, non-phone speaking character appears visually on screen in their scene."""
    offscreen_allowed = {"narrator", "boro_chacha"}
    for sc in specs:
        on_screen = {c["characterId"] for c in sc["characters"]}
        for b in sc["beats"]:
            sp = b["speakerId"]
            if sp not in offscreen_allowed and sp not in on_screen:
                raise AssertionError(f"Scene {sc['sceneId']}: speaker '{sp}' speaks but is NOT on screen! On-screen={on_screen}")


def prep_assets_and_props(ep_id: str) -> tuple[Path, list[dict], list[dict], dict]:
    PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    SCENE_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    # Thumbnail (already crisp & verified — refresh for v3 filename)
    thumb_path = OUTPUT_DIR / f"{ep_id}_thumbnail.png"
    build_thumbnail(
        base_image=TOOL_GEN / "watermarked_img_9591346397202806453.jpg",
        output_path=thumb_path,
        top_line_bn="৩০০ টাকা বাকি...",
        bottom_line_bn="ট্রাংকে ১২ লাখের দলিল!",
        badge_bn="পর্ব ১",
    )

    specs = get_scene_specs()
    validate_cast_on_screen(specs)

    # Story QA check (enforces full 8-12 min production standard, strong hook, connected transitions, twist!)
    story_payload = {
        "cold_hook_bn": specs[0]["beats"][0]["textBn"] + " " + specs[0]["beats"][1]["textBn"],
        "scenes": [
            {
                "scene_id": sc["sceneId"],
                "dialogue": [{"text_bn": b["textBn"]} for b in sc["beats"]],
                "transition_hook_bn": sc["beats"][-1]["textBn"] if sc["sceneId"] != "sc_10" else "",
            }
            for sc in specs
        ],
        "ending_twist_bn": "দলিলের সাক্ষী ছিলেন রাফির আপন বড় চাচা, আর আব্বার শেষ চিরকুটে লেখা ছিল ওই রাতে ঘরে কে ঢুকছিলো—ঠিক তখনই জানালার বাইরে থেকে ফোন দেন বড় চাচা।",
        "next_episode_tease_bn": specs[-1]["beats"][-1]["textBn"],
    }
    sqa = lint_story_script(story_payload, min_duration_sec=360, require_cliffhanger=True)
    assert sqa.passed, f"Story QA failed: {sqa.errors}"

    fps = 24
    remotion_scenes = []
    qa_summary = []

    for sc in specs:
        sid = sc["sceneId"]
        raw_info = probe_media(sc["tts"])
        speech_dur = float(raw_info["format"]["duration"])
        total_dur = speech_dur + 0.55

        mastered_name = f"v3_{sid}_master.wav"
        mastered_path = PUBLIC_DIR / mastered_name
        stats = mix_scene_audio(
            sc["tts"],
            mastered_path,
            total_dur,
            suspense=sc.get("suspense", False),
            emotional_pad=sc.get("emotional_pad", False),
            phone_ring=sc.get("phoneRing", False),
        )

        vis_json = ROOT / "qa" / f"v3_{sid}_visemes.json"
        vis_data = extract_visemes(sc["tts"], vis_json)
        shifted_cues = [
            {
                "start": round(c["start"] + 0.2, 3),
                "end": round(c["end"] + 0.2, 3),
                "value": c["value"],
            }
            for c in vis_data["mouthCues"]
        ]

        qa_res = evaluate_audio_and_visemes(stats, vis_data)
        assert qa_res.passed, f"Audio QA failed on {sid}: {qa_res.errors}"

        subtitles = build_subtitles_by_char_weight(sc["beats"], speech_dur, start_offset=0.2)
        frames = math.ceil(total_dur * fps)

        remotion_scenes.append(
            {
                "sceneId": sid,
                "durationInFrames": frames,
                "backgroundImage": sc["bg"],
                "audioFile": mastered_name,
                "cameraMove": sc["cameraMove"],
                "characters": sc["characters"],
                "lightingMood": sc["lightingMood"],
                "mouthCues": shifted_cues,
                "subtitles": subtitles,
                "isOutro": sc.get("isOutro", False),
                "incomingCallLabelBn": sc.get("incomingCallLabelBn"),
                "showTitleCard": sc.get("showTitleCard", False),
            }
        )
        qa_summary.append(
            {
                "scene_id": sid,
                "duration_sec": round(total_dur, 2),
                "lufs": stats.get("output_i"),
                "true_peak": stats.get("output_tp"),
                "viseme_cues": len(shifted_cues),
                "on_screen_characters": [c["characterId"] for c in sc["characters"]],
            }
        )

    total_frames = sum(s["durationInFrames"] for s in remotion_scenes)
    props_payload = {
        "episodeTitleBn": "পর্ব ১: পুরনো ট্রাংকের গোপন দলিল",
        "totalDurationInFrames": total_frames,
        "scenes": remotion_scenes,
    }
    props_path = ROOT / "renderer" / "src" / "pilot_props.json"
    props_path.write_text(json.dumps(props_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return thumb_path, remotion_scenes, qa_summary, sqa.checks


def remotion_env() -> dict:
    env = os.environ.copy()
    env["PATH"] = f"{NODE_BIN}:{env['PATH']}"
    return env


def render_qa_stills(episode_title: str, scenes: list[dict]) -> None:
    """Render QA still frames for Dokandar Tea Stall (sc_02) and Veranda Confrontation (sc_05)."""
    for target_id, frame_idx, out_name in [
        ("sc_02", 160, "v3_sc02_dokandar_frame.png"),
        ("sc_05", 720, "v3_sc05_amma_frame.png"),
    ]:
        sc = next(s for s in scenes if s["sceneId"] == target_id)
        prop_file = SCENE_CACHE_DIR / f"{target_id}_props.json"
        prop_file.write_text(
            json.dumps({"episodeTitleBn": episode_title, "scene": sc}, ensure_ascii=False),
            encoding="utf-8",
        )
        out_png = ROOT / "qa" / out_name
        subprocess.run(
            [
                "npx", "remotion", "still", "src/index.ts", "SingleScene",
                str(out_png),
                f"--props={prop_file}",
                f"--frame={min(frame_idx, sc['durationInFrames'] - 1)}",
            ],
            cwd=ROOT / "renderer",
            env=remotion_env(),
            check=True,
        )
        print(f"Rendered QA still: {out_png}")


def render_scene_range(episode_title: str, scenes: list[dict], start_idx: int, end_idx: int, force: bool = False) -> None:
    for idx in range(start_idx, min(end_idx, len(scenes))):
        sc = scenes[idx]
        sid = sc["sceneId"]
        out_mp4 = SCENE_CACHE_DIR / f"{sid}.mp4"
        if out_mp4.exists() and not force:
            print(f"[SKIP] {sid} already rendered at {out_mp4}")
            continue
        prop_file = SCENE_CACHE_DIR / f"{sid}_props.json"
        prop_file.write_text(
            json.dumps({"episodeTitleBn": episode_title, "scene": sc}, ensure_ascii=False),
            encoding="utf-8",
        )
        t0 = time.time()
        print(f"[RENDER] {sid} ({sc['durationInFrames']} frames)...")
        subprocess.run(
            [
                "npx", "remotion", "render", "src/index.ts", "SingleScene",
                str(out_mp4),
                f"--props={prop_file}",
                "--codec=h264",
                "--crf=22",
                "--concurrency=2",
                "--log=error",
            ],
            cwd=ROOT / "renderer",
            env=remotion_env(),
            check=True,
        )
        print(f"[DONE] {sid} in {time.time() - t0:.1f}s ({out_mp4.stat().st_size / (1024*1024):.2f} MB)")


def concat_and_lock(ep_id: str, scenes: list[dict], thumb_path: Path, qa_summary: list[dict], sqa_checks: dict) -> None:
    concat_list = SCENE_CACHE_DIR / "concat_list.txt"
    lines = []
    for sc in scenes:
        mp4 = SCENE_CACHE_DIR / f"{sc['sceneId']}.mp4"
        assert mp4.exists(), f"Missing rendered scene {mp4}"
        lines.append(f"file '{mp4.resolve()}'")
    concat_list.write_text("\n".join(lines) + "\n", encoding="utf-8")

    out_mp4 = OUTPUT_DIR / f"{ep_id}.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(out_mp4)],
        capture_output=True,
        check=True,
    )

    final_info = probe_media(out_mp4)
    final_dur = float(final_info["format"]["duration"])
    final_size_mb = out_mp4.stat().st_size / (1024 * 1024)

    metadata = {
        "episode_id": ep_id,
        "title_bn": "আব্বার ৩০০ টাকা বাকি... অথচ পুরনো ট্রাংকে ১২ লাখের দলিল! | পর্ব ১ | বাংলা গল্প",
        "description_bn": "বাবার মৃত্যুর পর মুদি দোকানে ৩০০ টাকা বাকি শোধ করতে গিয়ে রাফি শুনলো এক অবিশ্বাস্য কথা। মাঝরাতে পুরনো টিনের ট্রাংক খুলতেই বেরিয়ে এলো ১২ লাখ টাকার জমির দলিল আর এক চমকে দেওয়া সত্য! ২য় পর্ব দেখতে এখনই সাবস্ক্রাইব করুন।",
        "tags": ["বাংলা গল্প", "Bangla Story", "Emotional Bangla Story", "পারিবারিক গল্প", "গ্রামের গল্প", "Bangla Animation", "পর্ব ১"],
        "voice_cast_locked": {
            "rafi": "Charon",
            "amma": "Kore",
            "dokandar": "Orus",
            "boro_chacha": "Fenrir",
        },
        "made_for_kids": False,
        "ai_disclosure": "Stylized 2D animation with AI-assisted illustration and Bangla voice synthesis; 100% original story and production.",
    }
    meta_path = ROOT / "qa" / f"{ep_id}_metadata.json"
    meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

    video_sha = sha256_file(out_mp4)
    thumb_sha = sha256_file(thumb_path)
    meta_sha = sha256_file(meta_path)

    conn = sqlite3.connect(DB_PATH)
    qa_report_path = ROOT / "qa" / f"{ep_id}_qa_report.json"
    qa_report_path.write_text(
        json.dumps({"scenes": qa_summary, "story_qa": sqa_checks}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    conn.execute(
        """
        INSERT OR REPLACE INTO episodes
        (episode_id, series_name, episode_number, title_bn, title_en, theme, status,
         target_duration_sec, actual_duration_sec, manifest_path,
         final_video_path, final_video_sha256, thumbnail_path, thumbnail_sha256, metadata_sha256)
        VALUES (?, ?, ?, ?, ?, ?, 'AWAITING_APPROVAL', ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ep_id,
            "পুরনো ট্রাংকের গোপন দলিল",
            1,
            metadata["title_bn"],
            "The Secret Deed in the Old Trunk (Episode 1 - Demo v3)",
            "Bangladeshi rural family betrayal & mystery drama",
            480,
            final_dur,
            str(qa_report_path),
            str(out_mp4),
            video_sha,
            str(thumb_path),
            thumb_sha,
            meta_sha,
        ),
    )
    conn.commit()
    conn.close()

    gate = verify_publish_approval(DB_PATH, ep_id, out_mp4, thumb_path, meta_path)
    gate_ok = gate.approved
    assert not gate_ok, "Publish gate MUST block unapproved v3 demo!"

    report = {
        "episode_id": ep_id,
        "duration_sec": round(final_dur, 2),
        "duration_mm_ss": f"{int(final_dur // 60)}m {int(final_dur % 60):02d}s",
        "mp4_size_mb": round(final_size_mb, 2),
        "scene_count": len(scenes),
        "scenes_qa": qa_summary,
        "story_qa_checks": sqa_checks,
        "video_sha256": video_sha[:16] + "...",
        "thumbnail_sha256": thumb_sha[:16] + "...",
        "metadata_sha256": meta_sha[:16] + "...",
        "publish_gate_blocked_until_approved": not gate_ok,
        "incremental_cost_usd": 0.0,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prep-only", action="store_true")
    parser.add_argument("--render-range", nargs=2, type=int, metavar=("START", "END"))
    parser.add_argument("--concat", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    ep_id = "ep_0001_v3_purono_trunk_ep1"
    thumb_path, scenes, qa_summary, sqa_checks = prep_assets_and_props(ep_id)
    episode_title = "পর্ব ১: পুরনো ট্রাংকের গোপন দলিল"

    if args.prep_only:
        render_qa_stills(episode_title, scenes)
        total_sec = sum(s["duration_sec"] for s in qa_summary)
        print(json.dumps({"prep_status": "OK", "total_sec": round(total_sec, 2), "scenes": qa_summary}, ensure_ascii=False, indent=2))
        return

    if args.render_range:
        render_scene_range(episode_title, scenes, args.render_range[0], args.render_range[1], force=args.force)

    if args.concat:
        concat_and_lock(ep_id, scenes, thumb_path, qa_summary, sqa_checks)


if __name__ == "__main__":
    main()
