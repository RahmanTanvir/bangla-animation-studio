# Bangla Storytelling Bible & Channel Strategy (v2 — Retention & Twist Upgrade)

## 1. Original Studio Positioning
- **Genre:** Realistic Bangladeshi family, social-emotional, and suspenseful social-realism animated drama (`bn-BD`).
- **Audience:** Adults and families (18–55+) in Bangladesh and the global Bangladeshi diaspora.
- **IP & Anti-Copying Rule:** Never reuse plots, character names, titles, thumbnails, voices, or dialogue from `@BulbulIslam-BM` or any other channel. Study *structural mechanics* (hooks, pacing, emotional turns, cliffhangers), never copy content.

## 2. Episode Length Standards (Benchmarked to Niche)
- **Standard Daily Serialized Episode (`পর্ব ১`, `পর্ব ২`, `পর্ব ৩`):** **8–12 minutes** (~1,050–1,550 Bangla words at ~125–130 WPM including emotional pauses).
- **Weekly Compiled Full Story (`পর্ব ১-৩ একসাথে` / `পুরা গল্প`):** **18–30 minutes** (3 connected episodes stitched with seamless bridges, maximizing watch time and mid-roll ad revenue).
- **Rendering Strategy for 8–12 Min Episodes on Free Cloud CPU:** Split each episode into 8–12 scene chunks rendered in parallel matrix jobs on GitHub Actions (4 vCPU runners), keeping total wall-clock render time under **12–15 minutes per episode**.

## 3. Mandatory Cold Hook Rules (First 10–15 Seconds)
**BANNED:** Small talk (*"বৃষ্টিতে ভিজা আসলি কেন?"*, *"চা খাও"*), slow weather exposition, or generic channel intros.
Every episode MUST open at **0:00** with one of four high-tension hook patterns:
1. **Gut-Punch Spoken Accusation / Dialogue:** Drop mid-confrontation (*"বাপের মরা মুখ দেখতে আইছিস, নাকি জমির দলিল খুঁজতে?"*).
2. **Raw First-Person Confession / Guilt:** An uncomfortable truth the narrator hid for years (*"পনেরো বছর আমি আব্বারে লোভী ভাবছি—অথচ যেদিন উনার ট্রাংক খুললাম, নিজের চোখে বিশ্বাস হয় নাই।"*).
3. **Social Humiliation / Status Reversal:** A sharp, relatable insult in front of family or village elders that demands justice.
4. **Shocking Contradiction:** Two facts that cannot both be true (*"আব্বা মারা যাওয়ার আগের রাতেও দোকানে ৩০০ টাকা বাকি ছিল—তাহলে উনার বালিশের নিচে ১২ লাখ টাকার চেক আসলো কোত্থেকে?"*).

## 4. Connected Story Arc & Mandatory Scene Transition Hooks
No scene may feel like a standalone vignette. Every scene (Scenes 1 through N-1) MUST end with a **transition hook (`transition_hook_bn`)**—an open loop, unanswered question, sudden interruption, or revealed clue that pulls the viewer directly into the next scene:
- *Bad transition:* Scene ends with character finishing tea -> fade to black -> next scene in bedroom.
- *Good transition:* Amma freezes mid-sentence when she hears a metallic click from the bedroom -> *"কিন্তু ঘরের ভিতর থেইকা ওই শব্দটা কার ছিল? বাড়িতে তো আমরা দুইজন ছাড়া কেউ নাই!"* -> hard cut to bedroom door.

## 5. Mandatory Ending Twist & Subscribe Cliffhanger (Final 25–35 Seconds)
Never wrap up a serialized episode neatly with a predictable moral speech. Every `পর্ব ১` or `পর্ব ২` MUST end with:
1. **The False Resolution (85% mark):** The protagonist thinks they finally understand the truth.
2. **The Unexpected Twist (93% mark):** A sudden second clue, hidden name on the back of a page, unexpected phone call, or quiet confession from a witness flips the entire story upside down.
3. **The Unresolved Cliffhanger + Subscribe Push (Final 15s):** Cut immediately at peak curiosity (*"খামের পিছনে যে নামটা লেখা ছিল, সেইটা আমার না... ওই লোকটা কে, আর আব্বার সাথে তার কী সম্পর্ক? জানতে চোখ রাখুন আগামীকালের ২য় পর্বে—সাবস্ক্রাইব করে বেল বাটন চেপে রাখুন!"*).

## 6. Natural Colloquial Bangladeshi Bangla (`bn-BD`) Standards
- Use authentic lived Bangladeshi speech (`আব্বা/আম্মা`, `কইলাম`, `দেইখা`, `হইলো`, `জিগাইলো`, `পোলা`, `বইন`, `ট্যাকা/টাকা`) matching character background.
- Keep dialogue lines crisp (6–16 words per beat) for natural TTS pacing and accurate Rhubarb lip-sync.
- Use `config/bn_pronunciation_dict.json` for loanword pronunciation overrides without altering clean Bangla subtitle spelling.
