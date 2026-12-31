// The generated runtime initializes before this model script. Add the object
// on mount, then replace it on model repaint (as in a legacy SVG render).
let radiusFrame = 0;
function paintRadius() {
  const layer = document.getElementById("radius");
  const radius = 36 - radiusFrame;
  layer.innerHTML = `<line data-math-object="radius"
    x1="60" y1="50" x2="${60+radius}" y2="50" stroke="#1466ad" stroke-width="3"/>`;
}
paintRadius();
window.mathFixtureRepaint = () => { radiusFrame++; paintRadius(); };
