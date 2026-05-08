# Submission Guide

## What to Submit

You'll submit three deliverables:

1. **DESIGN.md** - Your design document
2. **Code changes** - Your implementation
3. **WALKTHROUGH.md** - Example demonstrating your solution

## Submission Method

1. Fork or clone this repository
2. Create a feature branch: `git checkout -b solution/your-name`
3. Add your implementation
4. Create the required documentation files
5. Push to your GitHub account
6. Share the repository link with your interview contact

**Branch naming**: `solution/firstname-lastname` or `solution/github-username`

## File Checklist

Before submitting, ensure you have:

- [ ] **DESIGN.md** - At project root
- [ ] **WALKTHROUGH.md** - At project root  
- [ ] **Modified/new code files** in `src/workflows/`
- [ ] **Tests** (optional but recommended) in `tests/`
- [ ] **Updated README** (if you changed setup instructions)
- [ ] **Git commits** with clear messages

## What to Include in Your Files

### DESIGN.md

Structure your design document to answer these questions:

```markdown
# Multi-Query Workflow Design

## Overview
- Brief summary of your approach (2-3 sentences)
- High-level graph structure (text or diagram)

## Decomposition Strategy
- How do you break down complex questions?
- LLM-based? Rule-based? Hybrid?
- Why did you choose this approach?

## Dependency Tracking
- How do you represent dependencies between queries?
- How do query results flow from one step to the next?
- Show an example of your dependency structure

## Graph Structure
- Describe your LangGraph nodes and edges
- Include a diagram or pseudocode
- Explain routing logic (conditional edges, loops)

## State Design
- Show your state TypedDict/class
- Explain what each field represents
- Why did you structure it this way?

## Error Handling
- What happens when a query fails?
- Retry logic? Fallback strategies?
- Partial results vs complete failure?

## Trade-offs
- What alternatives did you consider?
- Limitations of your approach?
- How would you extend it?

## Testing Strategy
- How would you test this system?
- What would you mock? What would you test end-to-end?
- How would you validate correctness?
```

**Length**: 3-5 pages (no maximum, but be concise)

### Code Implementation

**Required changes**:
- `src/workflows/state.py` - Extended state definition (or new state class)
- `src/workflows/multi_query.py` - Your new workflow (or modify existing)
- `src/api/main.py` - Integration with `/chat` endpoint (if needed)

**Optional additions**:
- `tests/test_multi_query.py` - Tests for your workflow
- `src/clients/mock.py` - Enhanced mock client
- `src/prompts/templates.py` - Additional prompt functions
- Any supporting utilities

**Code quality expectations**:
- Type hints where appropriate
- Docstrings for complex functions
- Comments explaining non-obvious logic
- Structured logging for key events
- Consistent with existing code style

**What we're NOT looking for**:
- 100% test coverage
- Perfect error handling for every edge case
- Production-ready prompt engineering
- UI enhancements

### WALKTHROUGH.md

Pick ONE complex question and walk through your system's execution:

```markdown
# Walkthrough: [Your chosen question]

## Question
"Show me customers who spent more than the average in the last quarter"

## Step 1: Question arrives at API
<Show initial state>

## Step 2: Decomposition
<Show how question is broken down>
- Query 1: ...
- Query 2: ...
- Dependencies: ...

## Step 3: Execute Query 1
<Show state before and after>
<Show SQL, results>

## Step 4: Execute Query 2
<Show how Query 1's result feeds into Query 2>
<Show state updates>

## Step 5: Synthesis
<Show how results are combined>
<Show final answer>

## Graph Execution Path
<Visual representation of which nodes were visited>

## Key Design Decisions
<Explain interesting choices made during this execution>
```

**Format options**:
- Step-by-step markdown (like above)
- Annotated code with detailed comments
- Unit test that logs state at each step
- Diagram with state transitions labeled

**Make it easy to follow** - we should be able to understand your system from this walkthrough alone.

## Evaluation Rubric

We'll assess your submission on:

### 1. LangGraph Understanding (30 points)

- **Excellent (25-30)**: Sophisticated use of conditional routing, loops, state management; idiomatic LangGraph patterns
- **Good (18-24)**: Correct use of nodes, edges, state; basic conditional logic; works as expected
- **Adequate (12-17)**: Basic graph structure; some issues with routing or state; partial functionality
- **Poor (0-11)**: Misunderstands LangGraph concepts; doesn't compile or run; major structural issues

**What we're looking for**:
- Appropriate node granularity (not too coarse, not too fine)
- Correct use of conditional edges for routing
- Clean state updates (return dicts, not mutations)
- Proper graph compilation and invocation

### 2. State Management (20 points)

- **Excellent (17-20)**: Clean, well-typed state schema; clear data flow; efficient updates; good separation of concerns
- **Good (13-16)**: Reasonable state structure; mostly clear data flow; minor inefficiencies
- **Adequate (9-12)**: State works but awkward structure; some confusion about what goes where
- **Poor (0-8)**: Confusing state structure; unclear data flow; frequent state inconsistencies

**What we're looking for**:
- TypedDict or Pydantic model with clear field names
- Explanation of what each field represents
- Clean boundaries between node responsibilities
- No unnecessary state bloat

### 3. Error Handling (15 points)

- **Excellent (13-15)**: Comprehensive error handling; retries with backoff; graceful degradation; informative error messages
- **Good (10-12)**: Handles major failure cases; basic retry logic; reasonable error propagation
- **Adequate (7-9)**: Some error handling; acknowledges failure modes in design doc
- **Poor (0-6)**: No error handling; doesn't consider failures

**What we're looking for**:
- At least one failure case handled (e.g., query 2 fails)
- Discussion of transient vs permanent failures
- Decision about partial results (show them or fail completely?)
- Logging of errors for debugging

### 4. Extensibility (15 points)

- **Excellent (13-15)**: Easy to add new query patterns; configuration-driven; minimal code changes needed; clear extension points
- **Good (10-12)**: Can add new patterns with moderate effort; some hard-coding but clear where to extend
- **Adequate (7-9)**: Works for implemented cases; extending would require significant changes
- **Poor (0-6)**: Highly specific to one example; brittle; hard-coded assumptions

**What we're looking for**:
- Can you add a new complex question type without rewriting the workflow?
- Is query planning separate from execution?
- Are patterns/heuristics configurable?

### 5. Clarity (10 points)

- **Excellent (9-10)**: Crystal-clear docs; readable code; excellent walkthrough; easy to understand
- **Good (7-8)**: Generally clear; minor ambiguities; walkthrough is helpful
- **Adequate (5-6)**: Some unclear sections; requires effort to understand; sparse comments
- **Poor (0-4)**: Confusing docs; hard to read code; no walkthrough or poor walkthrough

**What we're looking for**:
- Can someone else understand your system from the docs?
- Is code self-documenting (good names, types, docstrings)?
- Does walkthrough make execution clear?

### 6. Trade-off Reasoning (10 points)

- **Excellent (9-10)**: Thoughtful analysis of alternatives; clear justification; acknowledges limitations; discusses future improvements
- **Good (7-8)**: Considers alternatives; reasonable justification; some mention of trade-offs
- **Adequate (5-6)**: Mentions alternatives briefly; limited justification
- **Poor (0-4)**: No discussion of alternatives; no justification; doesn't acknowledge limitations

**What we're looking for**:
- "I chose X over Y because..."
- "This approach has limitation Z, which is acceptable because..."
- "In production, we'd need to address..."
- "I'd test this hypothesis by..."

### Bonus Points (up to 10 extra)

- **Retry logic with exponential backoff** (+2)
- **Confidence scoring for decomposition** (+2)
- **Testing strategy documented with examples** (+2)
- **Streaming progress updates (SSE)** (+2)
- **Observability/debugging aids** (+1)
- **Parallel query execution** (+2)
- **Additional creative features** (+1-3)

**Total possible**: 100 + 10 bonus = 110 points

### Score interpretation

- **90+**: Excellent - Strong hire signal
- **75-89**: Good - Positive signal, follow-up discussion
- **60-74**: Adequate - Some concerns, deeper dive needed
- **<60**: Poor - Significant concerns

## Common Pitfalls to Avoid

### 1. Over-engineering

**Bad**: Implementing a full query optimizer with cost-based planning

**Good**: Simple pattern matching or single LLM call to decompose

**Remember**: This is a prototype to demonstrate your thinking, not production code.

### 2. Under-engineering

**Bad**: Hardcoding logic for exactly one question

**Good**: Showing how the system would generalize to similar questions

**Balance**: Make it work for your example, but design for extensibility.

### 3. Ignoring LangGraph

**Bad**: Implementing your own orchestration with `if/else` and loops

**Good**: Using LangGraph's conditional edges, loops, and state management

**Why**: We want to see LangGraph expertise, not general Python.

### 4. No documentation

**Bad**: Code-only submission with no design doc

**Good**: Clear DESIGN.md explaining your approach before code

**Remember**: We're evaluating your design thinking, not just coding.

### 5. Mock LLM guilt

**Bad**: Spending hours on prompt engineering to make LLM calls work

**Good**: Hardcoded responses, focus on orchestration

**Why**: We told you mocking is acceptable - believe us!

### 6. Scope creep

**Bad**: Building a UI, adding authentication, deploying to AWS

**Good**: Focusing on the core workflow problem

**Remember**: You have 1.5-2.5 hours. Prioritize ruthlessly.

## Questions Before Submitting

Review these before you submit:

- [ ] Can someone understand my system from reading DESIGN.md?
- [ ] Does my code actually run? (`uv run uvicorn src.api.main:app --reload`)
- [ ] Can I demonstrate my solution with a curl command?
- [ ] Did I explain my design trade-offs?
- [ ] Is my walkthrough clear and detailed?
- [ ] Did I handle at least one error case?
- [ ] Is my state design documented?
- [ ] Did I avoid over-engineering?
- [ ] Is my submission complete (all required files)?

## After Submission

### Timeline

1. **Submission**: You send us your solution
2. **Review**: We review within 2-3 business days
3. **Feedback**: We'll reach out with decision or follow-up questions
4. **Interview**: If proceeding, we'll schedule a technical discussion (60 min)

### Follow-up Interview

If your submission is strong, we'll schedule a follow-up to discuss:

- **Your design**: Walk us through your thinking
- **Extensions**: How would you handle X? What if we added Y?
- **Trade-offs**: Why this approach vs alternatives?
- **Production**: What would change for production deployment?
- **Experience**: Relate this to your past work

**Not a grilling** - collaborative discussion about design and engineering judgment.

## Support

### Getting Help

**Technical issues with starter repo**:
- Email your interview contact
- We'll respond within 1 business day

**Unclear requirements**:
- Make a reasonable assumption
- Document it in DESIGN.md
- We'll discuss in follow-up

**Running over time**:
- Submit what you have
- Add a "Not Completed" section listing what's missing
- Partial solution with good docs > rushed complete solution

### Resources

- **LangGraph docs**: https://langchain-ai.github.io/langgraph/
- **FastAPI docs**: https://fastapi.tiangolo.com/
- **Existing code**: `src/workflows/simple_query.py` is your best reference

## Final Checklist

Before clicking "submit":

- [ ] All required files present (DESIGN.md, WALKTHROUGH.md, code)
- [ ] Code runs without errors
- [ ] Git commits are clear and atomic
- [ ] Documentation is complete and proofread
- [ ] You're proud of what you're submitting

## Good Luck!

We're excited to see your solution. Remember:

- **Focus on design thinking**, not perfection
- **Use LangGraph properly**, don't reinvent orchestration
- **Document your reasoning**, not just your code
- **Keep it simple**, avoid scope creep
- **Ask questions** if anything is unclear

Looking forward to reviewing your submission!
