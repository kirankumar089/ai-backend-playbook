# Learning guidelines

How this academy works, how to get the most from it, and the rules it holds itself to.

## How to study a lesson

1. **Read the lede and the objectives first.** If you can already do everything listed, skip to the exercise and try it cold.
2. **Read in order.** Every lesson has 17 steps, always in the same order. Step 1 to 3 say what the thing is, why it exists and why you should care. Steps 4 to 9 explain how it works and let you run it. Steps 10 to 14 put it in context: where it is used, how it goes wrong, and what else you could use. Steps 15 to 17 test and stretch you.
3. **Run the code.** Do not read the Python implementation: type it, run it, change one thing, and predict the result before you run it again.
4. **Do the exercise before ticking the lesson.** A lesson is *complete* only when you tick it, and you tick it only after the exercise works. The academy never marks a lesson complete for you, because generating a page is not the same as learning its contents.
5. **Answer the interview questions aloud**, without looking, then compare with the answer. The answers explain the reasoning on purpose: a memorised answer fails on the first follow-up.
6. **Write three lines in `LEARNING_NOTES.md`**: what you learned, what is still shaky, what you would ask a senior engineer.

## Rules the academy holds itself to

- **Why before how.** Every concept starts with the problem it solves.
- **Nothing is assumed.** Abbreviations are expanded the first time they appear. A lesson never relies on a term an earlier lesson has not introduced; if it must, it says so and links to the prerequisite.
- **Build it by hand, then use the library.** You write gradient descent before calling an optimiser, a transformer layer's arithmetic before importing one, an agent loop before adopting a framework.
- **Run it before quoting it.** Every output shown in a lesson was produced by running the code on the machine named next to it. If a number was not measured, the lesson says it is an estimate, or leaves it out.
- **Separate what was measured from what is explained.** An experiment on a toy dataset shows that code works. It does not show that a method is good in general, and lessons say which of the two they are claiming.
- **Verify, do not recall.** Facts about papers, history, products, prices and benchmarks are checked against a primary source on the day the lesson is written. `references/index.html` records what was read and when. Anything that could not be verified is left out or labelled.
- **Diagrams carry information the prose does not.** If a sentence would do, it is a sentence.
- **State the cost.** Every technology comes with what it costs to run, in compute, memory, money, and attention, and when it is unnecessary.
- **Trade-offs, not winners.** No tool is "the best". A recommendation comes with the situation in which it would be wrong.

## Hardware rules

Your laptop has 16 GB of RAM and an RTX 4050 with 6 GB of VRAM. Every hands-on exercise is designed to fit. Where something does not fit (for example, fine-tuning a 7-billion-parameter model), the lesson says so, shows the arithmetic, and tells you what to rent and roughly what it costs instead. You will never be asked to train a foundation model on your laptop.

## What "essential" means

Each module is marked *Essential* (every AI engineer needs it), *Working knowledge* (understand it well enough to choose and debug), or *Specialist depth* (research or infrastructure roles). Spend your time accordingly, and do not feel guilty skipping Specialist depth on a first pass.

## Resuming

When you open this project in Claude Code, say "continue". The assistant reads `PROGRESS.md`, `LEARNING_NOTES.md` and `PROJECT_TRACKER.md`, tells you where you stopped and what to revise, and proposes the next lesson. It does not write the next lesson until you ask for it, so that each one is checked before the next is built on it.
