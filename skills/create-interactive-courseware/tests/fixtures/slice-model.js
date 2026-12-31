// An original analytic regression fixture, not a required topic, data source, or style.
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.SliceFixture = factory();
})(globalThis, function () {
  const objects = {sphereA:{source:"解析方程 x²+y²+z²=R²；非实测",kind:"解析模型",
    frame:"球心为原点，z 向上；截面平行 xy",unit:"mm"}};
  const initial = {object:"sphereA",model:{R:2},probe:{z:0},view:{elevation:30}};
  function sample(id, {R}, {z}) {
    // Detector defined only for sphere A. No fictitious reading for a padded volume.
    if (id !== "sphereA" || !Number.isFinite(R) || R <= 0 || !Number.isFinite(z))
      throw new RangeError("Expected sphereA, R > 0 and finite z");
    const a = Math.abs(z);
    if (a === 0) return {state:"circle", radius:R};
    if (a > R) return {state:"absent", radius:null};
    if (a === R) return {state:"tangent", radius:0};
    return {state:"circle", radius:Math.sqrt(R-a) * Math.sqrt(R) * Math.sqrt(1+a/R)};
  }
  return {objects,initial,sample};
});
