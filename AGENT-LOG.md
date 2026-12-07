# Coding Agent Log

| Date | Issue | What the agent did | What I checked |
| --- | --- | --- | --- |

| 2026-09-28 | Dataset research issue | Helped identify the UCI dataset, explain its columns, and draft the dataset notes | I downloaded the CSV, inspected its columns, counted both labels with Python, and reviewed the notes |  

| 2026-09-28 | #2 | Helped draft the URL inspection script and explain its output | I ran the script on the downloaded CSV, checked the counts, and decided to remove exact repeats before the train/test split |

| 2026-09-28 | #3 | Helped write the duplicate removal and train/test split script | I ran it twice, checked the group sizes, and confirmed zero URLs appear in both groups |

| 2026-12-05 | URL model draft | Helped build a TF-IDF/logistic regression baseline, command-line checker, and tests | Automated tests and training ran in an isolated checkout; I reran data inspection, training, the URL checker, and all three automated tests on my PC |

| 2026-12-05 | Local browser demo | Helped build a local web page and Python prediction endpoint using the existing saved model | Six automated tests and a real model request ran in an isolated checkout; I opened the browser page on my PC, checked a URL, and ran all six tests |

| 2026-12-05 | Test-set error analysis | Helped write an aggregate analysis of model mistakes by HTTP and HTTPS URL scheme | An automated test ran in an isolated checkout; I ran the analysis on the full CSV on my PC and reviewed the group counts |

| 2026-12-05 | Model signal display | Helped add weighted URL character patterns to the local browser demo | Eight automated tests and a saved-model check ran in an isolated checkout; I reopened the page on my PC and saw the predicted label and contributing fragments |

| 2026-12-05 | Separate-source check | Helped draft an evaluator for Aalto PhishStorm, including label mapping, format comparison and a data audit | Nine automated tests ran in an isolated checkout; I downloaded PhishStorm, ran the full analysis on my PC, and reviewed the large number of false alarms |
