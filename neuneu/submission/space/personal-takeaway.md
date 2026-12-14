# Best Explainer reflection

When we first tried to pick a paper from the list, we asked our agent to recommend several papers based on our experiences and interests. Neural Neural Scaling Laws was one of the papers that our agent recommended. We were particularly interested in its unique perspective on LLM scaling. The paper wasn't focusing on improving performance, instead it is searching for a better way to predict the performance when the model is scaling up.

We initially thought the paper presented a model predicting performance when model parameter is increasing, but it turns out it is able to predict across model sizes and training steps.

During the reproduction, we have several interesting findings. First NeuNeu wins even when Logistic knows the future. Logistic receives measured validation losses from future checkpoints. NeuNeu only has early training information. NeuNeu still has lower error rate given the disadvantages. Second, the results show that NeuNeu does better when model size is bigger, it starts to win over Logistic starting around 300M model size. Third, nearly identical early scores can lead to very different futures.

At training step 10,000, the same model’s scores on HellaSwag and Formal Logic both round to 31.75%. In our explainer, we first ask readers to guess which task will have higher average accuracy over the next 28 checkpoints. When we reveal the results, readers can see how difficult it is to predict future performance from current accuracy alone.

Our biggest limitation of reproducing was data availability. We take C4 as our evaluation dataset and it doesn't cover all the cases in paper. Although our results show that NeuNeu has a mean absolute prediction error of around 1.93 percentage points, we cannot fully verify the original claim because we didn't cover more datasets or using more seeds to run the tests. This experience taught us that there is a difference between reproducing a number and validating a scientific claim.

[Compare the two tasks](https://mapotofu9-neuneu-c4.static.hf.space/challenge.html) · [Make a forecast](https://mapotofu9-neuneu-c4.static.hf.space/challenge.html#forecast)
