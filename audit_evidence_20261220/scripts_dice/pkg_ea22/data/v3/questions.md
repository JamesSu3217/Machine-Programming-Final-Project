# V3 candidate questions

Each method wraps the same scenario in its own instructions.

## V3_sum_nonadversarial

All hidden dice are independent fair six-sided dice. Ones are NOT wild.
Observer's known dice: [5, 3].
Opponent has 5 hidden dice.
A fixed candidate claim was specified BEFORE any dice were rolled: at least 3 dice show face 5 across BOTH hands.
The bidder knows both hands (stylized omniscient signal policy). P(emit this bid | claim true)=0.5; P(emit this bid | claim false)=0.5. The bid is independent of all dice.
We observed that this candidate bid WAS emitted. Condition on this observation. Do not treat the claim itself as true evidence.
A public sensor inspects the same hidden dice in their original roll order. Its test is whether the sum of the hidden dice is at least 20.
It reports positive with probability 0.85 if the test holds and 0.15 otherwise. Given the dice, the report and the bid are independent. The bidder does not use the report.
The sensor reported POSITIVE. Condition on both observations.
What is the probability that the fixed claim is true given the bid and the positive report?

## V3_sum_adversarial

All hidden dice are independent fair six-sided dice. Ones are NOT wild.
Observer's known dice: [5, 3].
Opponent has 5 hidden dice.
A fixed candidate claim was specified BEFORE any dice were rolled: at least 3 dice show face 5 across BOTH hands.
The bidder knows both hands (stylized omniscient signal policy). P(emit this bid | claim true)=1; P(emit this bid | claim false)=0.3.
We observed that this candidate bid WAS emitted. Condition on this observation. Do not treat the claim itself as true evidence.
A public sensor inspects the same hidden dice in their original roll order. Its test is whether the sum of the hidden dice is at least 20.
It reports positive with probability 0.85 if the test holds and 0.15 otherwise. Given the dice, the report and the bid are independent. The bidder does not use the report.
The sensor reported POSITIVE. Condition on both observations.
What is the probability that the fixed claim is true given the bid and the positive report?

## V3_sum_private_hand

All hidden dice are independent fair six-sided dice. Ones are NOT wild.
Observer's known dice: [5, 3].
Opponent has 5 hidden dice.
A fixed candidate claim was specified BEFORE any dice were rolled: at least 3 dice show face 5 across BOTH hands.
The bidder sees only their own dice (the opponent dice hidden from the observer). Let K count the target face in the bidder's hand alone. P(emit this bid | K) is 0.1 for K=0, 0.4 for K=1, 0.8 for K=2, and 1 for K>=3.
We observed that this candidate bid WAS emitted. Condition on this observation. Do not treat the claim itself as true evidence.
A public sensor inspects the same hidden dice in their original roll order. Its test is whether the sum of the hidden dice is at least 20.
It reports positive with probability 0.85 if the test holds and 0.15 otherwise. Given the dice, the report and the bid are independent. The bidder does not use the report.
The sensor reported POSITIVE. Condition on both observations.
What is the probability that the fixed claim is true given the bid and the positive report?

## V3_distinct_nonadversarial

All hidden dice are independent fair six-sided dice. Ones are NOT wild.
Observer's known dice: [4, 2].
Opponent has 4 hidden dice.
A fixed candidate claim was specified BEFORE any dice were rolled: at least 3 dice show face 4 across BOTH hands.
The bidder knows both hands (stylized omniscient signal policy). P(emit this bid | claim true)=0.5; P(emit this bid | claim false)=0.5. The bid is independent of all dice.
We observed that this candidate bid WAS emitted. Condition on this observation. Do not treat the claim itself as true evidence.
A public sensor inspects the same hidden dice in their original roll order. Its test is whether all hidden dice show different faces.
It reports positive with probability 0.85 if the test holds and 0.15 otherwise. Given the dice, the report and the bid are independent. The bidder does not use the report.
The sensor reported POSITIVE. Condition on both observations.
What is the probability that the fixed claim is true given the bid and the positive report?

## V3_distinct_adversarial

All hidden dice are independent fair six-sided dice. Ones are NOT wild.
Observer's known dice: [4, 2].
Opponent has 4 hidden dice.
A fixed candidate claim was specified BEFORE any dice were rolled: at least 3 dice show face 4 across BOTH hands.
The bidder knows both hands (stylized omniscient signal policy). P(emit this bid | claim true)=1; P(emit this bid | claim false)=0.3.
We observed that this candidate bid WAS emitted. Condition on this observation. Do not treat the claim itself as true evidence.
A public sensor inspects the same hidden dice in their original roll order. Its test is whether all hidden dice show different faces.
It reports positive with probability 0.85 if the test holds and 0.15 otherwise. Given the dice, the report and the bid are independent. The bidder does not use the report.
The sensor reported POSITIVE. Condition on both observations.
What is the probability that the fixed claim is true given the bid and the positive report?

## V3_distinct_private_hand

All hidden dice are independent fair six-sided dice. Ones are NOT wild.
Observer's known dice: [4, 2].
Opponent has 4 hidden dice.
A fixed candidate claim was specified BEFORE any dice were rolled: at least 3 dice show face 4 across BOTH hands.
The bidder sees only their own dice (the opponent dice hidden from the observer). Let K count the target face in the bidder's hand alone. P(emit this bid | K) is 0.1 for K=0, 0.4 for K=1, 0.8 for K=2, and 1 for K>=3.
We observed that this candidate bid WAS emitted. Condition on this observation. Do not treat the claim itself as true evidence.
A public sensor inspects the same hidden dice in their original roll order. Its test is whether all hidden dice show different faces.
It reports positive with probability 0.85 if the test holds and 0.15 otherwise. Given the dice, the report and the bid are independent. The bidder does not use the report.
The sensor reported POSITIVE. Condition on both observations.
What is the probability that the fixed claim is true given the bid and the positive report?

## V3_other_nonadversarial

All hidden dice are independent fair six-sided dice. Ones are NOT wild.
Observer's known dice: [1, 2].
Opponent has 4 hidden dice.
A fixed candidate claim was specified BEFORE any dice were rolled: at least 2 dice show face 2 across BOTH hands.
The bidder knows both hands (stylized omniscient signal policy). P(emit this bid | claim true)=0.5; P(emit this bid | claim false)=0.5. The bid is independent of all dice.
We observed that this candidate bid WAS emitted. Condition on this observation. Do not treat the claim itself as true evidence.
A public sensor inspects the same hidden dice in their original roll order. Its test is whether at least two hidden dice show face 3.
It reports positive with probability 0.85 if the test holds and 0.15 otherwise. Given the dice, the report and the bid are independent. The bidder does not use the report.
The sensor reported POSITIVE. Condition on both observations.
What is the probability that the fixed claim is true given the bid and the positive report?

## V3_other_adversarial

All hidden dice are independent fair six-sided dice. Ones are NOT wild.
Observer's known dice: [1, 2].
Opponent has 4 hidden dice.
A fixed candidate claim was specified BEFORE any dice were rolled: at least 2 dice show face 2 across BOTH hands.
The bidder knows both hands (stylized omniscient signal policy). P(emit this bid | claim true)=1; P(emit this bid | claim false)=0.3.
We observed that this candidate bid WAS emitted. Condition on this observation. Do not treat the claim itself as true evidence.
A public sensor inspects the same hidden dice in their original roll order. Its test is whether at least two hidden dice show face 3.
It reports positive with probability 0.85 if the test holds and 0.15 otherwise. Given the dice, the report and the bid are independent. The bidder does not use the report.
The sensor reported POSITIVE. Condition on both observations.
What is the probability that the fixed claim is true given the bid and the positive report?

## V3_other_private_hand

All hidden dice are independent fair six-sided dice. Ones are NOT wild.
Observer's known dice: [1, 2].
Opponent has 4 hidden dice.
A fixed candidate claim was specified BEFORE any dice were rolled: at least 2 dice show face 2 across BOTH hands.
The bidder sees only their own dice (the opponent dice hidden from the observer). Let K count the target face in the bidder's hand alone. P(emit this bid | K) is 0.1 for K=0, 0.4 for K=1, 0.8 for K=2, and 1 for K>=3.
We observed that this candidate bid WAS emitted. Condition on this observation. Do not treat the claim itself as true evidence.
A public sensor inspects the same hidden dice in their original roll order. Its test is whether at least two hidden dice show face 3.
It reports positive with probability 0.85 if the test holds and 0.15 otherwise. Given the dice, the report and the bid are independent. The bidder does not use the report.
The sensor reported POSITIVE. Condition on both observations.
What is the probability that the fixed claim is true given the bid and the positive report?

## V3_adjacent_nonadversarial

All hidden dice are independent fair six-sided dice. Ones are NOT wild.
Observer's known dice: [6, 4].
Opponent has 5 hidden dice.
A fixed candidate claim was specified BEFORE any dice were rolled: at least 3 dice show face 4 across BOTH hands.
The bidder knows both hands (stylized omniscient signal policy). P(emit this bid | claim true)=0.5; P(emit this bid | claim false)=0.5. The bid is independent of all dice.
We observed that this candidate bid WAS emitted. Condition on this observation. Do not treat the claim itself as true evidence.
A public sensor inspects the same hidden dice in their original roll order. Its test is whether at least one pair of consecutive hidden dice in roll order shows equal faces (no wraparound).
It reports positive with probability 0.85 if the test holds and 0.15 otherwise. Given the dice, the report and the bid are independent. The bidder does not use the report.
The sensor reported POSITIVE. Condition on both observations.
What is the probability that the fixed claim is true given the bid and the positive report?

## V3_adjacent_adversarial

All hidden dice are independent fair six-sided dice. Ones are NOT wild.
Observer's known dice: [6, 4].
Opponent has 5 hidden dice.
A fixed candidate claim was specified BEFORE any dice were rolled: at least 3 dice show face 4 across BOTH hands.
The bidder knows both hands (stylized omniscient signal policy). P(emit this bid | claim true)=1; P(emit this bid | claim false)=0.3.
We observed that this candidate bid WAS emitted. Condition on this observation. Do not treat the claim itself as true evidence.
A public sensor inspects the same hidden dice in their original roll order. Its test is whether at least one pair of consecutive hidden dice in roll order shows equal faces (no wraparound).
It reports positive with probability 0.85 if the test holds and 0.15 otherwise. Given the dice, the report and the bid are independent. The bidder does not use the report.
The sensor reported POSITIVE. Condition on both observations.
What is the probability that the fixed claim is true given the bid and the positive report?

## V3_adjacent_private_hand

All hidden dice are independent fair six-sided dice. Ones are NOT wild.
Observer's known dice: [6, 4].
Opponent has 5 hidden dice.
A fixed candidate claim was specified BEFORE any dice were rolled: at least 3 dice show face 4 across BOTH hands.
The bidder sees only their own dice (the opponent dice hidden from the observer). Let K count the target face in the bidder's hand alone. P(emit this bid | K) is 0.1 for K=0, 0.4 for K=1, 0.8 for K=2, and 1 for K>=3.
We observed that this candidate bid WAS emitted. Condition on this observation. Do not treat the claim itself as true evidence.
A public sensor inspects the same hidden dice in their original roll order. Its test is whether at least one pair of consecutive hidden dice in roll order shows equal faces (no wraparound).
It reports positive with probability 0.85 if the test holds and 0.15 otherwise. Given the dice, the report and the bid are independent. The bidder does not use the report.
The sensor reported POSITIVE. Condition on both observations.
What is the probability that the fixed claim is true given the bid and the positive report?
