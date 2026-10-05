### Vocadito, voicing-independent pitch accuracy: RPA (RCA) per condition

| Estimator | clean | pink10 | pink0 | reverb_pink20 | humproxy |
|---|---|---|---|---|---|
| swiftf0 | 0.980 (0.981) | 0.977 (0.978) | 0.962 (0.965) | 0.831 (0.832) | – |
| fcpe | 0.988 (0.989) | 0.983 (0.985) | – | – | – |
| pyin | 0.968 (0.969) | 0.957 (0.958) | – | 0.817 (0.819) | – |
| yin | 0.955 (0.964) | 0.940 (0.951) | 0.784 (0.830) | 0.802 (0.814) | – |
| swipe | 0.976 (0.977) | 0.907 (0.908) | 0.437 (0.440) | 0.741 (0.747) | – |
| praat | 0.951 (0.966) | 0.943 (0.956) | 0.773 (0.785) | 0.783 (0.792) | – |
| rapt | 0.968 (0.972) | 0.936 (0.940) | 0.707 (0.720) | 0.826 (0.831) | – |
| dio | 0.918 (0.926) | 0.745 (0.757) | 0.178 (0.186) | 0.617 (0.632) | – |

### Vocadito, clean: voicing and octave errors at each method's default threshold

| Estimator | VR | VFA | OA (default thr) | OA (oracle thr) [thr] | octave err (% ref-voiced frames) | gross err >50c |
|---|---|---|---|---|---|---|
| swiftf0 | 0.978 | 0.158 | 0.925 | 0.933 [0.7] | 0.13 | 3.9 % |
| fcpe | 0.996 | 0.253 | 0.906 | 0.941 [0.58] | 0.11 | 1.4 % |
| pyin | 0.995 | 0.406 | 0.841 | 0.889 [0.02] | 0.14 | 3.4 % |
| yin | 0.999 | 0.623 | 0.759 | n/a (binary) | 1.16 | 4.3 % |
| swipe | 0.989 | 0.362 | 0.864 | n/a (binary) | 0.16 | 1.4 % |
| praat | 0.972 | 0.179 | 0.907 | n/a (binary) | 1.58 | 2.2 % |
| rapt | 0.996 | 0.259 | 0.894 | n/a (binary) | 0.47 | 5.7 % |
| dio | 0.962 | 0.255 | 0.861 | n/a (binary) | 1.40 | 6.5 % |

### OA under degradation (default thr / oracle thr)

| Estimator | pink10 | pink0 | reverb_pink20 | humproxy |
|---|---|---|---|---|
| swiftf0 | 0.930 / 0.938 | 0.922 / 0.923 | 0.726 / 0.730 | – |
| fcpe | 0.879 / 0.946 | – | – | – |
| pyin | 0.888 / 0.897 | – | 0.697 / 0.726 | – |
| yin | 0.619 / – | 0.514 / – | 0.533 / – | – |
| swipe | 0.912 / – | 0.620 / – | 0.678 / – | – |
| praat | 0.923 / – | 0.836 / – | 0.706 / – | – |
| rapt | 0.930 / – | 0.798 / – | 0.741 / – | – |
| dio | 0.799 / – | 0.450 / – | 0.650 / – | – |

### Clean RPA by singer register (per-track mean; low = avg MIDI<=53, n=14; high = avg MIDI>=58, n=22)

| Estimator | low-register RPA | high-register RPA | all |
|---|---|---|---|
| fcpe | 0.986 | 0.989 | 0.988 |
| pyin | 0.967 | 0.970 | 0.968 |

### Timing (30 s Vocadito clip)

| Estimator | threads | CPU-time × RT | wall × RT | load avg |
|---|---|---|---|---|

### Synthetic whistle (784–2349 Hz melody with vibrato/glides), RPA

| Estimator | direct (fmax=4 kHz where allowed) | 2× downshift then ×2 |
|---|---|---|
| swiftf0 | 0.870 | 0.993 |
| rmvpe | 0.315 | 0.891 |
| fcpe | 0.363 | 0.906 |
| crepe_tiny | 0.806 | 0.989 |
| pesto | 0.928 | 0.998 |
| basicpitch | 0.893 | 0.961 |
| pyin | 0.950 | 0.980 |
| yin | 0.946 | 0.978 |
| swipe | 0.987 | 0.926 |
| praat | 1.000 | 1.000 |
| rapt | 0.326 | 0.907 |
| harvest | 0.961 | 0.891 |
| dio | 0.543 | 0.978 |

### Synthetic low male hum (65–123 Hz harmonic source, nasal resonance, light noise), RPA / octave err

| Estimator | RPA | octave err | gross err |
|---|---|---|---|
| swiftf0 | 0.998 | 0.0 % | 0.9 % |
| fcpe | 0.998 | 0.0 % | 0.2 % |
| crepe_tiny | 0.998 | 0.0 % | 0.2 % |
| pesto | 0.993 | 0.0 % | 0.7 % |
| basicpitch | 0.943 | 0.0 % | 5.0 % |
| pyin | 0.998 | 0.0 % | 0.2 % |
| yin | 0.998 | 0.0 % | 0.2 % |
| swipe | 0.994 | 0.0 % | 0.6 % |
| praat | 0.998 | 0.0 % | 0.0 % |
| rapt | 0.980 | 0.0 % | 1.3 % |
| harvest | 1.000 | 0.0 % | 0.0 % |
| dio | 0.998 | 0.0 % | 0.0 % |
