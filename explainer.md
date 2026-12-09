# Explainer: HR attrition and workforce analytics

*Spoken walkthrough, 156 words.*

I took a public HR dataset of 1,470 employees from IBM and asked a simple question: who leaves, and from where? The baseline attrition rate in the file is 16.1%, so roughly one in six people.

Two things stood out. People who work overtime leave at 30.5%, against 10.4% for people who do not, about 2.9 times higher. And people in their first two years leave at 29.8%, while people past eleven years leave at 8.1%. Put the two together and new joiners working overtime sit at 51.0%.

What I would tell an HR team: the first-year overtime group is where the money goes. What I would not claim is that overtime causes people to leave. The file is one snapshot with no dates and no exit reasons, so it shows a pattern, not a cause. I checked every number twice, once in pandas and once in SQL, and the dashboard recalculates the same figures live.
