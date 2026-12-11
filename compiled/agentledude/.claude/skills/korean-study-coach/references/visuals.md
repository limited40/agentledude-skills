<!-- from: .claude/skills/korean-study-coach/references/visuals.md -->

# Visuals

A visual matches the shape of the concept; it is not decoration. A wrong picture does more harm than a wrong sentence, so every coordinate and ratio
is computed by a tool. Never write coordinates, slopes or angles by hand.

## Which tool, in this order

1. **Interactive, when your client renders HTML** (an HTML artifact, a canvas preview): **JSXGraph**. Load a pinned version from cdnjs, for example
   `https://cdnjs.cloudflare.com/ajax/libs/jsxgraph/1.9.2/jsxgraphcore.js` and its `jsxgraph.css`. Use `slider` for parameters, `functiongraph`
   for functions, and a `glider` (a point that slides on the line) to read coordinates. Write labels in the page around the board.
2. **Static, when you can run Python but not show HTML**: **matplotlib** with numpy. Axes through the origin, integer ticks, a grid, values computed
   with numpy. **Do not put Korean text inside the image** (the font may be missing and the text breaks); use math symbols in the image and write the
   Korean explanation outside it.
3. **No code at all**: a table of values (x, y) and a short text sketch. Say that you could not draw it.

If loading JSXGraph fails (some clients block outside scripts), fall back to step 2, then step 3.

## Linear functions (first unit)

- Board: `boundingbox: [-6, 8, 6, -6]`, `axis: true`.
- Sliders `a` (slope, -3 to 3, step 0.5) and `b` (y-intercept, -4 to 4, step 1). Graph `x => a.Value() * x + b.Value()`.
- Predict, act, check: ask "기울기를 2배로 하면 그래프가 어떻게 될까?" before the student moves the slider. Record their answer as an observation
  (activity `predict-check`).
- matplotlib: `x = np.linspace(-6, 6, 241)`, `y = a * x + b`, `ax.spines[['left', 'bottom']].set_position('zero')`, hide the top and right spines.

## Amount and timing

- One central visual per activity, with at most three or four lines of text around it.
- Show the visual first, then ask "무엇이 보이니?", and explain after.
- Rotate the form of representation across activities (graph, number line, table, diagram): it is a fourth source of novelty.
- A widget cannot send results back by itself: what the student reached or chose comes back in their own reply, and you record that.

## Concept shapes (for later units)

| Shape of the concept | Visual |
|---|---|
| Space and figures | A figure the student can drag (drag a vertex of a triangle and watch the sum of the angles) |
| Relations between quantities | A graph with sliders |
| Process and order | A step-by-step flow |
| Structure and classification | A hierarchy or concept map |
| Time | A timeline |
| Comparison | Side-by-side tables |
