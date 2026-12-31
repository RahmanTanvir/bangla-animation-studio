from pipelines.story_qa import lint_story_script


def test_story_qa_rejects_weak_short_disconnected_pilot():
    weak_script = {
        "cold_hook_bn": "বাবা, বৃষ্টিতে ভিজা আসলি কেন? চা-টা খা।",
        "scenes": [
            {"scene_id": "sc_01", "dialogue": [{"text_bn": "হ্যালো আম্মা।"}], "transition_hook_bn": ""},
            {"scene_id": "sc_02", "dialogue": [{"text_bn": "গল্প শেষ।"}], "transition_hook_bn": ""},
        ],
        "ending_twist_bn": "",
        "next_episode_tease_bn": "",
    }
    res = lint_story_script(weak_script, min_duration_sec=480, require_cliffhanger=True)
    assert not res.passed
    assert not res.checks["strong_cold_hook"]
    assert not res.checks["connected_transition_hooks"]
    assert not res.checks["unexpected_ending_twist"]
    assert not res.checks["target_episode_length"]


def test_story_qa_accepts_full_connected_serialized_episode():
    # Build a realistic 8-scene, ~950-word (~520s) connected serialized Bangla script fixture
    filler_dialogue = " ".join(["আব্বার পুরনো হিসাবের খাতায় প্রতিটা টাকার তারিখ লেখা ছিল, কিন্তু একটা পাতা ছেঁড়া।"] * 10)
    scenes = [
        {
            "scene_id": f"sc_{i:02d}",
            "dialogue": [{"text_bn": filler_dialogue}],
            "transition_hook_bn": "কিন্তু খামের পিছনে যে আরেকটা নাম লেখা ছিল, সেটা দেখেই রাফির হাত কাঁপতে লাগলো।",
        }
        for i in range(1, 9)
    ]
    strong_script = {
        "cold_hook_bn": "আব্বা মারা যাওয়ার আগের রাতেও মুদি দোকানে তিনশো টাকা বাকি ছিল, তাহলে উনার ট্রাংকে বারো লাখ টাকার দলিল আসলো কোত্থেকে?",
        "scenes": scenes,
        "ending_twist_bn": "দলিলের নিচে সাক্ষী হিসেবে যার সই ছিল, সে কোনো বাইরের লোক না—সে ছিল রাফির নিজের আপন বড় চাচা, যিনি দশ বছর আগে বলেছিলেন আব্বার নাকি কোনো জমিই ছিল না।",
        "next_episode_tease_bn": "বড় চাচা কেন এই দলিল লুকিয়ে রেখেছিলেন? জানতে সাবস্ক্রাইব করে অপেক্ষা করুন ২য় পর্বের!",
    }
    res = lint_story_script(strong_script, min_duration_sec=480, require_cliffhanger=True)
    assert res.passed, f"Expected pass, got errors: {res.errors}"
    assert res.estimated_duration_sec >= 480
