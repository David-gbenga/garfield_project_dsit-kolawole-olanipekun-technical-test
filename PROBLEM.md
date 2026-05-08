# Technical Test: Multi-Turn Query Planning

## Overview

You'll be extending Garfield, a conversational BI agent, to handle complex questions that require multiple database queries with dependencies.

**What you'll deliver**:
1. Design document explaining your approach
2. Implementation (code + tests)
3. Example walkthrough demonstrating your solution, or what that walkthrough would look like if you are unable to reach something that runs within the time of this task.

**Time**: 1.5 to 2 hours

## Context: What Works Today

Garfield currently handles **simple, single-query questions**:

**Example**: "What was the total revenue in Q1 2024?"

**Flow**:
1. LLM generates SQL: `SELECT SUM(revenue) FROM sales WHERE quarter = 'Q1-2024'`
2. Execute query → returns `2300000`
3. LLM formats answer: "Total revenue in Q1 2024 was $2.3M"

This is implemented as a simple linear LangGraph workflow in `src/workflows/simple_query.py`.

## The Problem

Users frequently ask **complex questions** that require multiple queries with dependencies. The current system fails on these.

### Example 1: Comparison + Analysis

**Question**: "Compare Q1 revenue across all regions and identify which products drove the most growth"

**Why it's complex**:
- Query 1: Get revenue by region for Q1 2024 vs Q1 2023
- Query 2: For regions with growth, get revenue breakdown by product
- Synthesis: Calculate growth rates and identify top contributors

**Current behavior**: Generates a single inadequate SQL query or fails

### Example 2: Dependent Queries

**Question**: "Show me customers who spent more than the average in the last quarter"

**Why it's complex**:
- Query 1: Calculate average spend
  ```sql
  SELECT AVG(total_spend) FROM customers WHERE quarter = 'Q1-2024'
  -- Returns: 45000
  ```
- Query 2: Filter customers above that average (depends on Query 1 result)
  ```sql
  SELECT customer_name, total_spend 
  FROM customers 
  WHERE total_spend > 45000 AND quarter = 'Q1-2024'
  ```

**Current behavior**: Tries to do it in one query, gets wrong results

### Example 3: Top-N + Drill-down

**Question**: "What's the conversion rate for our top 3 products?"

**Why it's complex**:
- Query 1: Identify top 3 products by revenue
- Query 2: Get conversion metrics for those specific products (depends on Query 1 results)

**Current behavior**: Retrieves conversion rates for all products, not just top 3

## More Examples

See `examples/complex_questions.txt` for additional test cases.

## Your Task

Design and implement a **multi-turn query planning system** that handles these complex scenarios.

### Requirements

Your solution must:

1. **Decompose complex questions** into simpler sub-queries
   - Detect when a question needs multiple queries
   - Break it down into executable steps
   - Identify dependencies (Query B needs results from Query A)

2. **Execute queries in correct order**
   - Respect dependencies
   - Pass results from one query as inputs to the next
   - Support at least basic sequential execution

3. **Handle failures gracefully**
   - What if Query 1 succeeds but Query 2 fails?
   - Consider retry logic for transient failures
   - Decide: return partial results or fail completely?

4. **Synthesize results coherently**
   - Combine results from multiple queries into one answer
   - Maintain context about what each query contributed
   - Format the final answer naturally

### Deliverables

#### 1. Design Document (`DESIGN.md`)

Answer these questions (30-45 min):

- **Decomposition strategy**: How do you break down complex questions?
  - Single LLM call to plan all queries upfront?
  - Iterative approach (execute, observe, plan next)?
  - Rule-based heuristics?
  
- **Dependency tracking**: How do you know Query B needs Query A's results?
  - Explicit dependency graph?
  - Implicit (query parameters reference previous results)?
  
- **Graph structure**: What LangGraph nodes/edges/routing do you need?
  - Draw a diagram or write pseudocode
  - Explain conditional routing logic
  
- **Error handling**: What happens when things fail?
  - Distinguish transient vs permanent failures
  - Retry strategy
  - Partial result handling
  
- **State shape**: What data flows between nodes?
  - Show your state TypedDict or class
  - Explain what each field represents
  
- **Trade-offs**: What alternatives did you consider?
  - Why did you choose your approach?
  - What are the limitations?
  - How would you test different strategies?

Include diagrams, pseudocode, or sketches as helpful.

#### 2. Implementation (60-90 min)

Extend the codebase to demonstrate your design:

**What to build**:
- Implement decomposition, execution, and synthesis logic
- Handle at least one error case 
- Integrate with `/chat` endpoint

**What you can skip**:
- **LLM calls can be mocked** - Use hardcoded logic for decomposition/formatting
- No need for real Athena integration (mock client is fine)
- Tests are optional (but encouraged to show your thinking)
- No UI development/changes needed 

#### 3. Example Walkthrough (`WALKTHROUGH.md`)

Pick ONE complex question and demonstrate your system (15-30 min):

Show:
- The input question
- How it gets decomposed (show sub-queries)
- State at each graph node
- Why the graph routes the way it does
- How results flow between queries
- The final synthesized answer

Format options:
- Step-by-step markdown with state snapshots
- Annotated code with detailed comments
- Unit test that logs each step
- Diagram with state transitions

Make it easy to follow!

### Constraints

- **Python + LangGraph only** - Must use actual LangGraph APIs
- **Extend, don't rewrite** - Build on the existing codebase
- **Mock LLMs OK** - Hardcoded responses are fine for the prototype
- **Keep it simple** - Focus on correctness over optimization

### Not Being Evaluated

- Prompt engineering quality (mocks are fine)
- Production deployment (we won't deploy your code)
- UI/UX design (API-only is sufficient)
- Complete test coverage (show your thinking, not exhaustive tests)

### Time Allocation

- **Design**: 30-45 min
- **Implementation**: 60-90 min
- **Walkthrough**: 15-30 min
- **Total**: 1.5-2.5 hours

If running over, submit what you have with clear notes about what's incomplete. Partial solution with good documentation is better than rushed code.

## Getting Help

**Starter repo issues**: If you hit bugs or setup problems, reach out to your interview contact.

**Unclear requirements**: Make a reasonable assumption and document it in your design doc.

**Environment problems**: Docker and LocalStack are optional - the mock client works fine without them.

## What Happens Next

1. We'll review your submission 
2. You'll discuss your submission with the panel at your technical interview
3. We'll explore extensions and trade-offs together

We're looking for engineering judgment and clear thinking, and communication. We're not after perfection, someone that writes the most code, or someone that tries the fanciest things.

Good luck! 🚀
