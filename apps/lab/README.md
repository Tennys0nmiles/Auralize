# Auralize Lab

A local app for checking each stage on its own, with built-in feedback (owner request, 2026-10-05).

```sh
/mnt/data/Auralize/venv/bin/python apps/lab/server.py      # then open http://127.0.0.1:8770
```

- **Melody:** record (count-in + click at a BPM, or Bars = 0 for free timing) → the transcribed notes as a piano roll over your pitch line, played on a plain piano and a plain synth (no effects). Judge notes/rhythm only.
- **Rhythm:** beatbox/clap → hits on a kick/snare/hat grid, played on a plain drum kit. Click a hit to correct its drum; corrections are stored as examples (`rhythm_examples.jsonl`) and used by a k-NN classifier once there are ≥ 2 per class.
- **Replicate:** imitate a synth sound or line → the line is transcribed and three different synth patches are fitted (breath/background silenced, noise layers capped for pitched takes); keys 1/2/3 play and pick an option, 0 = none fits, tags (too noisy/static, wrong character, …). ~20–60 s per take. The "profile" box uses your calibration profile.
- **Feedback:** 1/2/3 = right/mostly/wrong, letter keys toggle tags, N = note, Enter = save. Saved to `/mnt/data/Auralize/lab/feedback.jsonl` with the take id, settings and detector parameters.
- **Restart safely:** `apps/lab/restart.sh` (never use `pkill -f` with a pattern that appears in your own command line).
- **Keys:** R record/stop · O your take · P piano/kit · S plain synth · M mix · Space replay · Esc stop.
- **Advanced:** tweak detector parameters and re-analyse the same take (stored with the feedback, for tuning defaults).
- Takes, results and renders: `/mnt/data/Auralize/lab/{takes,renders}`. Latency defaults to the calibration profile's measured offset (`AURALIZE_PROFILE`).
