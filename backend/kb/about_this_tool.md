---
title: About this tool and its limits
source: project documentation
---
This prototype classifies a knee MRI exam (three planes: sagittal, coronal, axial) from the public MRNet dataset with one ResNet18 per plane, trained with cross-validation, and a logistic-regression stacker that combines the three planes.
It outputs probabilities for three labels: abnormal, ACL tear and meniscal tear. It is a research prototype, not a medical device, and must not be used to diagnose or to decide treatment.
Limits: training data come from one centre; evaluation is at exam level without patient identifiers; there is no external validation; the official validation split was explored earlier and is not a pristine test.
Fast mode encodes 8 slices per plane and full mode 16. Fast mode saves compute but the decision thresholds were tuned on full-mode predictions, so threshold calls are only shown in full mode.
