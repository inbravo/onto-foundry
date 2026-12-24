# Local regression check

Model `qwen2.5` (Ollama, temperature 0) · 2026-12-24 · table questions only

**Not an AWS Context result.**

Before: 8 / 15 · With all instructions: 10 / 15

| Id | Question | Before | After |
|---|---|---|---|
| AWS-01 | How many different products does the store sell? | ✅ | ✅ |
| AWS-02 | How many T-Shirt variants are available to buy right now? | ❌ | ✅ |
| AWS-03 | How many orders are still pending, and what are they worth in total? | ❌ | ✅ |
| AWS-04 | How many orders are there in each status? | ✅ | ✅ |
| AWS-05 | How many refunds has the store issued, and how much did they total? | ✅ | ✅ |
| AWS-06 | Which product brought in the most revenue from delivered orders? | ❌ | ✅ |
| AWS-07 | Which customer has placed the most orders? | ❌ | ❌ |
| AWS-08 | How many customers have never placed an order? | ✅ | ✅ |
| AWS-09 | How many saved payment methods of each kind do customers have? | ✅ | ✅ |
| AWS-10 | How many customers have had an order shipped somewhere other than their home address, and how many orders was that? | ✅ | ✅ |
| AWS-11 | Which state do the most customers live in? | ❌ | ❌ |
| AWS-12 | Which product has the single most expensive variant, and what does it cost? | ✅ | ✅ |
| AWS-13 | What is the combined balance of all customers' gift cards? | ❌ | ❌ |
| AWS-14 | How many orders include at least one laptop? | ❌ | ❌ |
| AWS-25 | How much did Ivan Hernandez pay for the delivered order they asked to exchange items from? | ✅ | ❌ |
