(() => {
  "use strict";
  const $ = (selector, root = document) => root.querySelector(selector);
  const finite = (form, name) => {
    const input = form.elements.namedItem(name);
    const value = Number(input.value);
    if (!input.value.trim() || !Number.isFinite(value)) {
      input.focus();
      throw new Error("Enter a finite numeric value for " + name + ".");
    }
    return value;
  };
  const fmt = (value, digits = 6) => new Intl.NumberFormat(undefined, {maximumSignificantDigits: digits}).format(value);
  const showTrace = (node, title, value, unit, equation, inputs, note) => {
    node.replaceChildren();
    const heading = document.createElement("strong"); heading.textContent = title;
    const result = document.createElement("span"); result.className = "trace-value"; result.textContent = fmt(value) + " " + unit;
    const eq = document.createElement("code"); eq.textContent = equation;
    const detail = document.createElement("span"); detail.textContent = inputs;
    const provenance = document.createElement("small"); provenance.textContent = note;
    node.append(heading, result, eq, detail, provenance);
  };
  const bindEquation = (formId, outputId, calculate) => {
    const form = document.getElementById(formId), output = document.getElementById(outputId);
    if (!form || !output) return;
    form.addEventListener("submit", event => {
      event.preventDefault();
      try { calculate(form, output); }
      catch (error) { output.textContent = error.message; output.dataset.state = "error"; }
    });
  };
  bindEquation("wind-power-form", "wind-power-result", (form, output) => {
    const rho=finite(form,"density"), area=finite(form,"area"), velocity=finite(form,"velocity");
    if (rho<=0 || area<=0 || velocity<0) throw new Error("Density and area must be positive; velocity cannot be negative.");
    const power=0.5*rho*area*Math.pow(velocity,3);
    showTrace(output,"Incident wind power",power,"W","P_wind = 0.5 × ρ × A × v³",
      "ρ = "+rho+" kg/m³ · A = "+area+" m² · v = "+velocity+" m/s",
      "Implemented algebraic equation only. Not turbine-extracted power, BEM or CFD.");
    output.dataset.state="success";
  });
  bindEquation("mechanical-power-form", "mechanical-power-result", (form, output) => {
    const torque=finite(form,"torque"), omega=finite(form,"angular-speed"), power=torque*omega;
    showTrace(output,"Rotational mechanical power",power,"W","P_mech = T × ω",
      "T = "+torque+" N·m · ω = "+omega+" rad/s",
      "Implemented algebraic equation only. No bearing, friction or shaft-loss model is applied.");
    output.dataset.state="success";
  });
  bindEquation("electrical-power-form", "electrical-power-result", (form, output) => {
    const voltage=finite(form,"voltage"), current=finite(form,"current"), power=voltage*current;
    showTrace(output,"DC electrical power",power,"W","P_DC = V × I",
      "V = "+voltage+" V · I = "+current+" A",
      "Implemented DC terminal equation only. No converter or generator efficiency is assumed.");
    output.dataset.state="success";
  });
  bindEquation("cmg-kinematics-form", "cmg-kinematics-result", (form, output) => {
    const wi=finite(form,"inner-rpm"), ws=finite(form,"modulator-rpm");
    const pi=2, po=5, ns=7, wo=(ns*ws-pi*wi)/po;
    showTrace(output,"Ideal outer rotor speed",wo,"rpm","ωₒ = (Nₛ × ωₛ − pᵢ × ωᵢ) / pₒ",
      "pᵢ = 2 · pₒ = 5 · Nₛ = 7 · ωᵢ = "+wi+" rpm · ωₛ = "+ws+" rpm",
      "Ideal kinematic relation only; no torque, force, loss or transient result. Fixed modulator gives ωₒ/ωᵢ = −2/5.");
    output.dataset.state="success";
  });
  const menu=document.querySelector(".nav-labs");
  if(menu) document.addEventListener("click",event=>{if(!menu.contains(event.target))menu.open=false;});
})();
