# PackTrust evaluation (cache, mode=strict)
| Metric | Unverified baseline | PackTrust gated |
|---|---|---|
| Silent errors (accepted & wrong) | 18 | 0 |
| Silent error rate (of accepted fields) | 19.35% | 0.00% (95% upper bound 7.27%) |
| Catch rate on corrupted/absent fields | 91.67% | 100.00% |
| Fields auto-accepted (coverage) | 100% of non-empty | 38.58% |
| Correct & trusted / all fields | 59.06% | 38.58% |

Cases: 30. Case-level silent error rate: 0.00%.
Document Q&A: {}.
By category (cases with a silent error / cases): {'real_photo_hard': '0/7', 'real_photo_clean': '0/12', 'real_photo_absent_fields': '0/6', 'low_light': '0/2', 'glare': '0/2', 'blur': '0/1'}
