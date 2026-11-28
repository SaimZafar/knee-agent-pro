---
title: How to read the slice contribution maps
source: project documentation
---
Each plane network pools slice features (maximum, mean or attention) and applies a linear layer; the stacker is also linear in the three plane scores.
So the stacked score (logit) for a label splits exactly into one contribution per slice plus a bias term, separately for each fold model. With maximum pooling, each feature is credited to the slice that provides its maximum.
Contributions shown in the app are averaged over the fold models in use. A positive contribution pushes the score towards a positive finding, a negative one pushes away.
They show where the model's evidence came from; they are not a diagnosis and do not prove that a finding lies in that slice.
