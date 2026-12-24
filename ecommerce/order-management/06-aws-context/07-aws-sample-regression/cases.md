# AWS sample regression

The 25 questions on the Evaluation tab of `agent-context-sample`. Questions and answers are AWS's.

Run them before and after a context change, with the same metrics. The score should not drop.

| Id | Question | Expected answer | Answered from |
|---|---|---|---|
| AWS-01 | How many different products does the store sell? | The store sells 50 products. | tables |
| AWS-02 | How many T-Shirt variants are available to buy right now? | 10 T-Shirt variants are available. | tables |
| AWS-03 | How many orders are still pending, and what are they worth in total? | 423 orders are pending, worth $727,580.50 in total. | tables |
| AWS-04 | How many orders are there in each status? | Orders by status: pending 423, delivered 373, cancelled 102, processed 102. | tables |
| AWS-05 | How many refunds has the store issued, and how much did they total? | The store issued 102 refunds totalling $174,087.69. | tables |
| AWS-06 | Which product brought in the most revenue from delivered orders? | Digital Camera, with $106,557.95 from delivered orders. | tables |
| AWS-07 | Which customer has placed the most orders? | Harper Johansson, with 9 orders. | tables |
| AWS-08 | How many customers have never placed an order? | 62 customers have never placed an order. | tables |
| AWS-09 | How many saved payment methods of each kind do customers have? | Saved payment methods: 239 credit cards, 234 gift cards, 222 PayPal accounts. | tables |
| AWS-10 | How many customers have had an order shipped somewhere other than their home address, and how many orders was that? | 163 customers, across 200 orders. | tables |
| AWS-11 | Which state do the most customers live in? | TX, with 112 customers. | tables |
| AWS-12 | Which product has the single most expensive variant, and what does it cost? | Espresso Machine, at $3,289.46. | tables |
| AWS-13 | What is the combined balance of all customers' gift cards? | $12,348.00 across 234 gift cards. | tables |
| AWS-14 | How many orders include at least one laptop? | 79 orders include a laptop. | tables |
| AWS-15 | Can a customer cancel an order that has already been processed? | No. Only orders that are still pending can be cancelled. | documents |
| AWS-16 | How long does a refund take to arrive? | Refunds to a gift card are immediate; refunds to other payment methods take 5 to 7 business days. | documents |
| AWS-17 | What reasons can a customer give for cancelling an order? | Either 'no longer needed' or 'ordered by mistake'. | documents |
| AWS-18 | Can a customer exchange a delivered shirt for a pair of shoes? | No. An item can only be exchanged for another variant of the same product. | documents |
| AWS-19 | How does support confirm who a customer is? | By finding their account from their email, or from their name and ZIP code. | documents |
| AWS-20 | Where can the refund for a returned item go? | To the original payment method or to an existing gift card. | documents |
| AWS-21 | What did Ivan Hernandez ask customer support to do about order #W5838674? | Ivan Hernandez asked to exchange the Espresso Machine (pressure: 15 bar to 9 bar) and the Laptop (processor: i5 to i7; ram: 16GB to 32GB; storage: 512GB SSD to 1TB SSD). | documents |
| AWS-22 | What did Fatima Wilson ask customer support to do about order #W5272531? | Fatima Wilson asked to return the Electric Kettle, Electric Toothbrush (x2), and Hiking Boots, with the refund going to their credit card. | documents |
| AWS-23 | What did Emma Smith ask customer support to do about order #W2417020? | Emma Smith asked to cancel the order, giving the reason 'no longer needed'. | documents |
| AWS-24 | What did Aarav Anderson ask customer support to do about order #W9300146? | Aarav Anderson asked to change the Desk Lamp (brightness: low to medium; power source: USB to AC adapter). | documents |
| AWS-25 | How much did Ivan Hernandez pay for the delivered order they asked to exchange items from? | $6,070.19, for order #W5838674. | tables |
