# From footage to story

Loudness and movement find *events*. A story is what those events mean to someone: who wants what, what gets in the way, what changes.
You can read that, from the words and pictures together, but only if you go through all of it before choosing anything. Choosing
"best moments" first is why automatic edits feel like a pile of clips.

**Flat footage:** sections 1-4 and the blind test apply as they are. Skip section 5's moves and `check`; hand `$D/story.md` to video-studio, whose edit follows the
paper edit row by row (source in-out, words, sound, job).

Order: **log → understand → one sentence → several shapes → paper edit → plan → blind test**. Write the results in `$D/story.md`.

## 1. Log: read everything

`python3 $T log FILE -o $D --lang vi --prompt "names, products, places"` (know the language? say it; names make the transcript much better).
Read `log.md` fully and open **every** `log-NN.jpg`. For a stretch you cannot explain: `python3 $T look FILE --from 40 --to 46 --yaw 20`
(flat: `--crop 0.3,0,0.32,1` = x,y,w,h, also a test of a vertical frame). For words that make no sense: `python3 $T hear FILE --from 40 --to 52 --lang vi`
listens to 10-20 s again; it is sometimes better, sometimes worse, so compare.
If someone mentions another recording (a screen capture, a second camera), look for that file beside this one or ask.
Then write down, before any opinion:

- **Cast**: one line per person or important object: a fixed name, how to recognise it, what they want, where they are (yaw, or place in a flat frame). Use the same
  name everywhere. An object can be a character (the broken part, the boat, the cake). Someone minor early may matter later: keep a "maybe" list.
- **Scenes**: split where place, time, goal or company changes, never in the middle of an exchange. Per scene:
  `time | who | what happens (seen) | what is said that matters | feeling at the start → at the end | what changed`.
- **So far**: after each scene rewrite one short running summary, and read the next scene with it in mind. That is how a small thing at 0:20
  turns out to be the set-up for 5:10. When done, go back over the first scenes once, knowing the end.

Keep apart **seen**, **heard** and **guessed**; mark guesses. Traps:
- The transcript is a machine's hearing. `?` lines, names and numbers are often wrong, children and overlapping voices most of all. Judge by
  sense, correct `transcript.json`, and ask the user about any doubtful line the film depends on.
- No `?` does not mean correct. Over silence or noise it invents whole lines, typically "subscribe to channel ..." near the end, or repeats one line.
- One phrase often holds two speakers. Use the `voice` line: a jump such as 130 Hz to 300 Hz is a change of speaker. Excited men go high and quiet
  children low, so check against the picture. Put who says what in `story.md`; correct wrong words in `transcript.json`, then run `log` again.
- A voice is not always the person in the picture: it may be a TV, a phone, someone behind the camera. Look whose mouth moves; in 360 look all round.
- Silence is content too: a look, a wait, hands working. Mark 2-3 places where nobody speaks and the picture carries it.

## 2. Find the story

Answer from the log, with times as evidence:

1. **Who** do we follow? **What do they want** here (small is fine: get the wheel to fit, see the sea)?
2. **What stands in the way**, and what is at stake if it fails?
3. **Where does it turn**: the moment after which things are different (success, failure, a discovery, a change of mood)?
4. **What does it cost or give**: how do they feel at the end compared with the start?
5. What **question** makes a stranger stay, and at which second is it answered?

Then one sentence: *"[Who] wants [what], but [obstacle], so [action], and in the end [change]."* Link scenes with **but** or **so**. If only
"and then" fits between two scenes, one of them is probably not part of this story.

Sometimes there is none: a nice view, a quiet walk. Do not invent one. Say so and offer: a short mood piece built on place and rhythm; a voice-over
from the user telling what it meant to them; or what to film to complete it. A **middle episode** has a question but no final answer. End on the new state (a date, a decision, the next problem) and never hint at a result
that is not in the footage. Things the footage cannot tell (why they came, what happened after)
are questions for the user, at most three, the ones that change the film.

| Footage | Usual question | Usual turn |
|---|---|---|
| Making, repairing | will it work? | the first test, the failure that explains itself |
| Trip, walk | is it worth it, will we get there? | the arrival, or what went wrong on the way |
| Sport, ride | can they do it? | the attempt after the fall |
| Family, children | what will they say or do? | the reaction, not the event |
| Party, event | who is this for? | the one private moment in the crowd |

## 3. Choose in small steps

Do these one after another, not in one go; each is easier to get right alone.

1. **Peaks**: score each scene 0-3 on *turn* (something changes), *feeling* (visible on a face or in a voice), *surprise*, *clear without explanation*.
   Loud but 0 on all four is not a highlight.
2. **What the peak needs**: the least a stranger must know for the peak to land. That is the set-up; it is often dull alone and still indispensable.
3. **Opening**: the question, or a true glimpse of the peak without its answer. Never one that promises something the film does not give.
4. **Ending**: the answer, then the reaction, a beat longer than feels necessary. Endings that are only "bye" are cut.
5. **Prune**: take each remaining scene out in your head. If nothing later becomes unclear or weaker, leave it out, however pretty.
6. **Order**: write **two or three different orders** (as it happened; peak first then back; from one person's side), one line each, compare them
   on "is it clear, does it build, does the end answer the opening", pick one and note why. One-shot ordering is where models are weakest.

## 4. Paper edit

A table in `story.md`, shown to the user before rendering when the film is longer than about 30 s or has speech:

`# | source in-out | who / picture | words, exactly as said | sound | job: hook, set-up, obstacle, turn, payoff, breath | why the next follows (but / so)`

- Read only the words column: the story should be clear with the picture off. Then only the picture column: it should be mostly clear on mute.
- Take cut points from the `voice` stretches, not from phrase times, which can be a second off. Leave 0.1-0.2 s around the voice.
- Quotes are exact. **Never cut or reorder speech so that someone seems to say or answer something they did not**, and do not take a reaction from
  another moment as an answer.
- Add up the length. First versions are too long: remove whole scenes before shaving seconds off all of them.
- Time order may change (peak first), but then the viewer must be able to tell.

## 5. Shape in the plan

Put the sentence in `"story"` and each row's job in `"why"`. Then angle and move follow from the job, not from what looks cool:

| Job | Angle | Move |
|---|---|---|
| Hook | what raises the question | `hold`, `crash`; `planet-in` if the place is the point |
| Set-up | wide enough to see where and who | `pan`, `pull` |
| Obstacle | the thing in the way, close | `push`, `hold` |
| Turn | the face, not the event, or both by `whip` at the same `at` | `hold`; `freeze` at most once |
| Payoff, breath | the face, then the place, let it last | `hold`, `pull`, `planet-out` |

- **The listener is often the better picture.** 360 has the listener too: keep the voice going with `"sound": second` while the picture shows
  someone else at that same second. Let sound run over a cut rather than cutting both together every time.
- When a cut cannot satisfy everything, keep in this order: feeling, story, rhythm, where the eye is, then continuity.
- Cut when a thought is finished: after the line lands or the look is understood. Hold important pictures until they are read.
- Move, then hold. A camera that never rests has no opinion about what matters.

## 6. Test it

1. `python3 $T check plan.json`: cuts inside sentences, repeated seconds, look-alike cuts, too many effects.
2. **Blind test**: give a helper agent only the draft's contact sheet and a transcript of the draft (`v360.py log draft.mp4`), not the plan. Ask: who is it about, what
   do they want, what changes, where were you lost or bored? Compare with your sentence. A mismatch is a fault of the film, not of the viewer.
   Without a helper, answer the questions yourself from the sheet alone.
3. Fix the biggest gap, usually a missing set-up or an unclear turn, and test again.
4. Tell the user the sentence, the shape chosen and rejected, and the guesses they should confirm. You cannot hear tone: ask them to judge the feeling.

## Where this comes from

- *HIVE*, arXiv 2507.02790: characters, dialogue and whole scenes first; then peaks, opening/ending and pruning as separate steps beat one-shot selection from a transcript.
- *From Shots to Stories*, arXiv 2505.12237: describe shots in words, write several orders, then choose; direct ordering by language models is weak.
- *PIGEONS*, arXiv 2610.16066: fixed identities plus a running summary keep long videos coherent.
- Documentary practice (paper edit, selects, string-out): roughmedia.app, hanna-eng.com, aspect.inc. Walter Murch's six criteria, *In the Blink of an Eye*, read through summaries.
- Agent skills read for method: joshcirre/editing-videos (MIT), vidmoat/skills (text CC BY 4.0), agamm/video-agent (MIT), kmilo93sd/agent-video-editor (MIT). 360 framing: instapov.com.
- The scoring, the table of usual questions and the job-to-move table are this skill's own working rules, not research results.