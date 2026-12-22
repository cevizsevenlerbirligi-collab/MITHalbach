"""Independent 2D Gmsh/GetDP model generator for the Javanmardi-Rahideh CMG case.

This generator creates a planar A_z magnetostatic model. It does not model
axial end effects, eddy currents, nonlinear B-H curves or dynamics.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

MU0 = 4.0e-7 * math.pi


def _sector_surface(lines: list[str], point_id: int, curve_id: int,
                    loop_id: int, surface_id: int, r_inner: float,
                    r_outer: float, center: float, width: float) -> tuple[int, int, int, int]:
    a0, a1 = center - width / 2.0, center + width / 2.0
    points = []
    for radius, angle in (
        (r_inner, a0), (r_outer, a0), (r_outer, a1), (r_inner, a1)
    ):
        x, y = radius * math.cos(angle), radius * math.sin(angle)
        lines.append(f"Point({point_id}) = {{{x:.16g}, {y:.16g}, 0, hFine}};")
        points.append(point_id)
        point_id += 1
    p1, p2, p3, p4 = points
    center_point = 1
    l1, outer_arc, l3, inner_arc = (
        curve_id, curve_id + 1, curve_id + 2, curve_id + 3
    )
    lines.extend([
        f"Line({l1}) = {{{p1}, {p2}}};",
        f"Circle({outer_arc}) = {{{p2}, {center_point}, {p3}}};",
        f"Line({l3}) = {{{p3}, {p4}}};",
        f"Circle({inner_arc}) = {{{p1}, {center_point}, {p4}}};",
        f"Curve Loop({loop_id}) = {{{l1}, {outer_arc}, {l3}, -{inner_arc}}};",
        f"Plane Surface({surface_id}) = {{{loop_id}}};",
    ])
    return point_id, curve_id + 4, loop_id + 1, surface_id + 1


def _annulus(lines: list[str], tag: int, r_inner: float, r_outer: float) -> int:
    outer, inner = tag, tag + 1
    lines.extend([
        f"Disk({outer}) = {{0, 0, 0, {r_outer:.16g}, {r_outer:.16g}}};",
        f"Disk({inner}) = {{0, 0, 0, {r_inner:.16g}, {r_inner:.16g}}};",
        f"annulus_{tag}[] = BooleanDifference{{ Surface{{{outer}}}; Delete; }} {{ Surface{{{inner}}}; Delete; }};",
    ])
    return tag + 10


def build_cmg_2d_geo(benchmark: dict, *, outer_radius_m: float = 0.1,
                     fine_mesh_size_m: float = 0.0008,
                     coarse_mesh_size_m: float = 0.004) -> str:
    """Return a conformal 2D Gmsh OpenCASCADE geometry for the full CMG section."""
    if not isinstance(benchmark, dict):
        raise ValueError("benchmark must be a dictionary")
    if not (0.0 < fine_mesh_size_m < coarse_mesh_size_m < outer_radius_m):
        raise ValueError("mesh sizes and outer radius are inconsistent")
    g, t = benchmark["geometry_m"], benchmark["topology"]
    radii = [
        float(g["shaft_outer_radius"]),
        float(g["inner_back_iron_outer_radius"]),
        float(g["inner_pm_outer_radius"]),
        float(g["inner_airgap_outer_radius"]),
        float(g["modulator_outer_radius"]),
        float(g["outer_airgap_outer_radius"]),
        float(g["outer_pm_outer_radius"]),
        float(g["outer_back_iron_outer_radius"]),
    ]
    if not (0 < radii[0] < radii[1] < radii[2] < radii[3] < radii[4]
            < radii[5] < radii[6] < radii[7] < outer_radius_m):
        raise ValueError("benchmark radial interfaces must be strictly ordered")
    if t["inner_pole_count"] % 2 or t["outer_pole_count"] % 2:
        raise ValueError("alternating PM polarity requires even pole counts")

    lines = [
        'SetFactory("OpenCASCADE");',
        f"hFine = {fine_mesh_size_m:.16g};",
        f"hCoarse = {coarse_mesh_size_m:.16g};",
        "Mesh.MeshSizeMin = hFine;",
        "Mesh.MeshSizeMax = hCoarse;",
        "Mesh.MeshSizeFromCurvature = 16;",
        "Mesh.MeshSizeExtendFromBoundary = 1;",
        "Point(1) = {0, 0, 0, hFine};",
        f"Disk(10) = {{0, 0, 0, {radii[0]:.16g}, {radii[0]:.16g}}};",
    ]
    tag = 20
    tag = _annulus(lines, tag, radii[0], radii[1])
    tag = _annulus(lines, tag, radii[2], radii[3])
    tag = _annulus(lines, tag, radii[4], radii[5])
    tag = _annulus(lines, tag, radii[6], radii[7])
    tag = _annulus(lines, tag, radii[7], outer_radius_m)

    point_id, curve_id, loop_id, surface_id = 1000, 1000, 1000, 1000
    inner_count = int(t["inner_pole_count"])
    inner_pitch = 2.0 * math.pi / inner_count
    inner_width = float(t["inner_pm_width_to_pole_pitch"]) * inner_pitch
    for j in range(inner_count):
        point_id, curve_id, loop_id, surface_id = _sector_surface(
            lines, point_id, curve_id, loop_id, surface_id,
            radii[1], radii[2], j * inner_pitch, inner_width,
        )
    inner_slot_width = inner_pitch - inner_width
    for j in range(inner_count):
        point_id, curve_id, loop_id, surface_id = _sector_surface(
            lines, point_id, curve_id, loop_id, surface_id,
            radii[1], radii[2], j * inner_pitch + inner_pitch / 2.0,
            inner_slot_width,
        )

    tooth_count = int(t["modulator_tooth_count"])
    tooth_pitch = 2.0 * math.pi / tooth_count
    tooth_width = (1.0 - float(t["slot_span_to_pitch"])) * tooth_pitch
    for j in range(tooth_count):
        point_id, curve_id, loop_id, surface_id = _sector_surface(
            lines, point_id, curve_id, loop_id, surface_id,
            radii[3], radii[4], j * tooth_pitch, tooth_width,
        )
    slot_width = tooth_pitch - tooth_width
    for j in range(tooth_count):
        point_id, curve_id, loop_id, surface_id = _sector_surface(
            lines, point_id, curve_id, loop_id, surface_id,
            radii[3], radii[4], j * tooth_pitch + tooth_pitch / 2.0,
            slot_width,
        )

    outer_count = int(t["outer_pole_count"])
    outer_pitch = 2.0 * math.pi / outer_count
    outer_width = float(t["outer_pm_width_to_pole_pitch"]) * outer_pitch
    for j in range(outer_count):
        point_id, curve_id, loop_id, surface_id = _sector_surface(
            lines, point_id, curve_id, loop_id, surface_id,
            radii[5], radii[6], j * outer_pitch, outer_width,
        )
    outer_slot_width = outer_pitch - outer_width
    for j in range(outer_count):
        point_id, curve_id, loop_id, surface_id = _sector_surface(
            lines, point_id, curve_id, loop_id, surface_id,
            radii[5], radii[6], j * outer_pitch + outer_pitch / 2.0,
            outer_slot_width,
        )

    lines.extend([
        "Coherence;",
        "shaft() = Closest {0, 0, 0} { Surface{:}; };",
        f"inner_back_iron() = Closest {{{(radii[0]+radii[1])/2:.16g}, 0, 0}} {{ Surface{{:}}; }};",
        f"inner_air_gap() = Closest {{{(radii[2]+radii[3])/2:.16g}, 0, 0}} {{ Surface{{:}}; }};",
        f"outer_air_gap() = Closest {{{(radii[4]+radii[5])/2:.16g}, 0, 0}} {{ Surface{{:}}; }};",
        f"outer_back_iron() = Closest {{{(radii[6]+radii[7])/2:.16g}, 0, 0}} {{ Surface{{:}}; }};",
        f"outer_air() = Closest {{{(radii[7]+outer_radius_m)/2:.16g}, 0, 0}} {{ Surface{{:}}; }};",
        'Physical Surface("Shaft", 100) = {shaft(0)};',
        'Physical Surface("InnerBackIron", 101) = {inner_back_iron(0)};',
        'Physical Surface("InnerAirGap", 102) = {inner_air_gap(0)};',
        'Physical Surface("OuterAirGap", 103) = {outer_air_gap(0)};',
        'Physical Surface("OuterBackIron", 104) = {outer_back_iron(0)};',
        'Physical Surface("OuterAir", 105) = {outer_air(0)};',
    ])

    # Query every individual PM, tooth and slot by an interior point after Coherence.
    inner_mid = 0.5 * (radii[1] + radii[2])
    for j in range(inner_count):
        center = j * inner_pitch
        lines.append(
            f"inner_pm_{j:02d}() = Closest {{{inner_mid*math.cos(center):.16g}, {inner_mid*math.sin(center):.16g}, 0}} {{ Surface{{:}}; }};"
        )
        lines.append(
            f'Physical Surface("InnerPM{j:02d}", {200+j}) = {{inner_pm_{j:02d}(0)}};'
        )
        slot_angle = center + inner_pitch / 2.0
        lines.append(
            f"inner_pm_slot_{j:02d}() = Closest {{{inner_mid*math.cos(slot_angle):.16g}, {inner_mid*math.sin(slot_angle):.16g}, 0}} {{ Surface{{:}}; }};"
        )
        lines.append(
            f'Physical Surface("InnerPMSlot{j:02d}", {220+j}) = {{inner_pm_slot_{j:02d}(0)}};'
        )

    mod_mid = 0.5 * (radii[3] + radii[4])
    for j in range(tooth_count):
        center = j * tooth_pitch
        x, y = mod_mid * math.cos(center), mod_mid * math.sin(center)
        lines.append(
            f"modulator_tooth_{j:02d}() = Closest {{{x:.16g}, {y:.16g}, 0}} {{ Surface{{:}}; }};"
        )
        lines.append(
            f'Physical Surface("ModulatorTooth{j:02d}", {300+j}) = {{modulator_tooth_{j:02d}(0)}};'
        )
        slot_angle = center + tooth_pitch / 2.0
        x, y = mod_mid * math.cos(slot_angle), mod_mid * math.sin(slot_angle)
        lines.append(
            f"modulator_slot_{j:02d}() = Closest {{{x:.16g}, {y:.16g}, 0}} {{ Surface{{:}}; }};"
        )
        lines.append(
            f'Physical Surface("ModulatorSlot{j:02d}", {320+j}) = {{modulator_slot_{j:02d}(0)}};'
        )

    outer_mid = 0.5 * (radii[5] + radii[6])
    for j in range(outer_count):
        center = j * outer_pitch
        x, y = outer_mid * math.cos(center), outer_mid * math.sin(center)
        lines.append(
            f"outer_pm_{j:02d}() = Closest {{{x:.16g}, {y:.16g}, 0}} {{ Surface{{:}}; }};"
        )
        lines.append(
            f'Physical Surface("OuterPM{j:02d}", {400+j}) = {{outer_pm_{j:02d}(0)}};'
        )
        slot_angle = center + outer_pitch / 2.0
        x, y = outer_mid * math.cos(slot_angle), outer_mid * math.sin(slot_angle)
        lines.append(
            f"outer_pm_slot_{j:02d}() = Closest {{{x:.16g}, {y:.16g}, 0}} {{ Surface{{:}}; }};"
        )
        lines.append(
            f'Physical Surface("OuterPMSlot{j:02d}", {420+j}) = {{outer_pm_slot_{j:02d}(0)}};'
        )

    lines.extend([
        "outer_boundary() = CombinedBoundary{ Surface{:}; };",
        'Physical Curve("OuterBoundary", 9000) = {outer_boundary()};',
        "MeshSize{ PointsOf{ Surface{:}; } } = hCoarse;",
    ])
    fine_groups = [f"inner_pm_{j:02d}(0)" for j in range(inner_count)]
    fine_groups += [f"inner_pm_slot_{j:02d}(0)" for j in range(inner_count)]
    fine_groups += [f"modulator_tooth_{j:02d}(0)" for j in range(tooth_count)]
    fine_groups += [f"modulator_slot_{j:02d}(0)" for j in range(tooth_count)]
    fine_groups += [f"outer_pm_{j:02d}(0)" for j in range(outer_count)]
    fine_groups += [f"outer_pm_slot_{j:02d}(0)" for j in range(outer_count)]
    fine_groups += ["inner_air_gap(0)", "outer_air_gap(0)"]
    lines.append(
        "MeshSize{ PointsOf{ Surface{" + ", ".join(fine_groups) +
        "}; } } = hFine;"
    )
    lines.extend(["Mesh 2;", ""])
    return "\n".join(lines)


def build_cmg_2d_getdp(benchmark: dict, *, magnetization_pattern: str) -> str:
    """Return an independent GetDP planar A_z FEM model with piecewise PM sources."""
    if magnetization_pattern not in ("piecewise_global_vector", "radial_local_components"):
        raise ValueError("unsupported magnetization_pattern")
    t = benchmark["topology"]
    materials = benchmark["materials"]
    mur_iron = float(materials["ferromagnetic_relative_permeability"])
    mur_pm = float(materials["pm_recoil_relative_permeability"])
    b_rem = float(materials["pm_remanence_t"])
    if mur_iron <= 0 or mur_pm <= 0 or b_rem <= 0:
        raise ValueError("material properties must be positive")
    m_equiv = b_rem / (MU0 * mur_pm)
    inner_count, outer_count = int(t["inner_pole_count"]), int(t["outer_pole_count"])
    tooth_count = int(t["modulator_tooth_count"])

    lines = [
        "// Independent 2D planar magnetostatic A_z FEM model.",
        "// Constitutive law: B = mu0*mu_r*H + B_rem.",
        "// GetDP source field hc = -B_rem/(mu0*mu_r), in A/m.",
        "Group {",
        "  Shaft = Region[100]; InnerBackIron = Region[101];",
        "  InnerAirGap = Region[102]; OuterAirGap = Region[103];",
        "  OuterBackIron = Region[104]; OuterAir = Region[105];",
        *[f"  InnerPM{j:02d} = Region[{200+j}];" for j in range(inner_count)],
        "  InnerPMs = Region[{ " + ", ".join(f"InnerPM{j:02d}" for j in range(inner_count)) + " }];",
        "  ModulatorTeeth = Region[{ " + ", ".join(str(300+j) for j in range(tooth_count)) + " }];",
        *[f"  OuterPM{j:02d} = Region[{400+j}];" for j in range(outer_count)],
        "  OuterPMs = Region[{ " + ", ".join(f"OuterPM{j:02d}" for j in range(outer_count)) + " }];",
        "  InnerPMSlots = Region[{ " + ", ".join(str(220+j) for j in range(inner_count)) + " }];",
        "  ModulatorSlots = Region[{ " + ", ".join(str(320+j) for j in range(tooth_count)) + " }];",
        "  OuterPMSlots = Region[{ " + ", ".join(str(420+j) for j in range(outer_count)) + " }];",
        "  Vol_M_Mag = Region[{InnerPMs, OuterPMs}];",
        "  Vol_NL_Mag = Region[{}];",
        "  Vol_Mag = Region[{Shaft, InnerBackIron, InnerPMs, InnerPMSlots, InnerAirGap, ModulatorTeeth, ModulatorSlots, OuterAirGap, OuterPMs, OuterPMSlots, OuterBackIron, OuterAir}];",
        "  Vol_L_Mag = Region[{Vol_Mag, -Vol_NL_Mag}];",
        "  Sur_Dir_Mag = Region[9000];",
        "  Dom_Hcurl_a_Mag_2D = Region[{Vol_Mag, Sur_Dir_Mag}];",
        "}",
        "Function {",
        "  mu0 = 4.e-7 * Pi;",
        f"  nu[Shaft] = 1. / (mu0 * {mur_iron:.16g});",
        f"  nu[InnerBackIron] = 1. / (mu0 * {mur_iron:.16g});",
        "  nu[InnerAirGap] = 1. / mu0;",
        "  nu[InnerPMSlots] = 1. / mu0;",
        "  nu[ModulatorSlots] = 1. / mu0;",
        "  nu[OuterPMSlots] = 1. / mu0;",
        "  nu[OuterAirGap] = 1. / mu0;",
        f"  nu[ModulatorTeeth] = 1. / (mu0 * {mur_iron:.16g});",
        f"  nu[OuterBackIron] = 1. / (mu0 * {mur_iron:.16g});",
        "  nu[OuterAir] = 1. / mu0;",
    ]
    for j in range(inner_count):
        center = j * 2.0 * math.pi / inner_count
        sign = -1.0 if j % 2 else 1.0
        if magnetization_pattern == "piecewise_global_vector":
            alpha = center + (math.pi if j % 2 else 0.0)
            hx, hy = -m_equiv * math.cos(alpha), -m_equiv * math.sin(alpha)
            expression = f"Vector[{hx:.16g}, {hy:.16g}, 0]"
        else:
            expression = (
                f"Vector[{-m_equiv*sign:.16g} * X[] / Sqrt[X[]^2 + Y[]^2], "
                f"{-m_equiv*sign:.16g} * Y[] / Sqrt[X[]^2 + Y[]^2], 0]"
            )
        lines.append(f"  hc[InnerPM{j:02d}] = {expression};")
        lines.append(f"  nu[InnerPM{j:02d}] = 1. / (mu0 * {mur_pm:.16g});")
    for j in range(outer_count):
        center = j * 2.0 * math.pi / outer_count
        sign = -1.0 if j % 2 else 1.0
        if magnetization_pattern == "piecewise_global_vector":
            alpha = center + (math.pi if j % 2 else 0.0)
            hx, hy = -m_equiv * math.cos(alpha), -m_equiv * math.sin(alpha)
            expression = f"Vector[{hx:.16g}, {hy:.16g}, 0]"
        else:
            expression = (
                f"Vector[{-m_equiv*sign:.16g} * X[] / Sqrt[X[]^2 + Y[]^2], "
                f"{-m_equiv*sign:.16g} * Y[] / Sqrt[X[]^2 + Y[]^2], 0]"
            )
        lines.append(f"  hc[OuterPM{j:02d}] = {expression};")
        lines.append(f"  nu[OuterPM{j:02d}] = 1. / (mu0 * {mur_pm:.16g});")
    lines.extend([
        "}",
        "Constraint {",
        "  { Name a_Mag_2D; Case { { Region Sur_Dir_Mag; Value 0.; } } }",
        "}",
        "FunctionSpace {",
        "  { Name Hcurl_a_Mag_2D; Type Form1P;",
        "    BasisFunction {",
        "      { Name se; NameOfCoef ae; Function BF_PerpendicularEdge;",
        "        Support Dom_Hcurl_a_Mag_2D; Entity NodesOf[All]; }",
        "    }",
        "    Constraint { { NameOfCoef ae; EntityType NodesOf; NameOfConstraint a_Mag_2D; } }",
        "  }",
        "}",
        "Jacobian { { Name Vol; Case { { Region All; Jacobian Vol; } } } }",
        "Integration {",
        "  { Name Int; Case { { Type Gauss; Case { { GeoElement Triangle; NumberOfPoints 4; } } } } }",
        "}",
        "Formulation {",
        "  { Name Magnetostatics_a_2D; Type FemEquation;",
        "    Quantity { { Name a; Type Local; NameOfSpace Hcurl_a_Mag_2D; } }",
        "    Equation {",
        "      Integral { [ nu[] * Dof{d a}, {d a} ]; In Vol_L_Mag; Jacobian Vol; Integration Int; }",
        "      Integral { [ hc[], {d a} ]; In Vol_M_Mag; Jacobian Vol; Integration Int; }",
        "    }",
        "  }",
        "}",
        "Resolution {",
        "  { Name Mag;",
        "    System { { Name Sys_Mag; NameOfFormulation Magnetostatics_a_2D; } }",
        "    Operation { Generate[Sys_Mag]; Solve[Sys_Mag]; SaveSolution[Sys_Mag]; }",
        "  }",
        "}",
        "PostProcessing {",
        "  { Name Mag; NameOfFormulation Magnetostatics_a_2D;",
        "    Quantity { { Name b; Value { Term { [ {d a} ]; In Vol_Mag; Jacobian Vol; } } } }",
        "  }",
        "}",
        "",
    ])
    return "\n".join(lines)


def build_cmg_2d_sample_points(benchmark: dict, *, samples_per_gap: int = 24) -> tuple[list[str], list[list[float]]]:
    if isinstance(samples_per_gap, bool) or not isinstance(samples_per_gap, int) or samples_per_gap < 8:
        raise ValueError("samples_per_gap must be an integer >= 8")
    g = benchmark["geometry_m"]
    radii = (
        0.5 * (float(g["inner_pm_outer_radius"]) + float(g["inner_airgap_outer_radius"])),
        0.5 * (float(g["modulator_outer_radius"]) + float(g["outer_airgap_outer_radius"])),
    )
    ids, points = [], []
    for gap, radius in zip(("inner", "outer"), radii):
        for j in range(samples_per_gap):
            theta = 2.0 * math.pi * (j + 0.5) / samples_per_gap
            ids.append(f"{gap}_airgap_{j:02d}")
            points.append([radius * math.cos(theta), radius * math.sin(theta), 0.0])
    return ids, points


def write_cmg_2d_case(case_directory, benchmark: dict, *,
                      magnetization_pattern: str, outer_radius_m: float = 0.1,
                      fine_mesh_size_m: float = 0.0008,
                      coarse_mesh_size_m: float = 0.004) -> dict:
    root = Path(case_directory)
    root.mkdir(parents=True, exist_ok=True)
    geo = build_cmg_2d_geo(
        benchmark, outer_radius_m=outer_radius_m,
        fine_mesh_size_m=fine_mesh_size_m,
        coarse_mesh_size_m=coarse_mesh_size_m,
    )
    pro = build_cmg_2d_getdp(
        benchmark, magnetization_pattern=magnetization_pattern
    )
    ids, points = build_cmg_2d_sample_points(benchmark)
    (root / "cmg_2d.geo").write_text(geo, encoding="utf-8")
    (root / "cmg_2d.pro").write_text(pro, encoding="utf-8")
    (root / "sample_points.json").write_text(
        json.dumps({"measurement_ids": ids, "points_xyz_m": points}, indent=2) + "\n",
        encoding="utf-8",
    )
    return {
        "geometry_file": "cmg_2d.geo",
        "model_file": "cmg_2d.pro",
        "measurement_ids": ids,
        "points_xyz_m": points,
        "magnetization_pattern": magnetization_pattern,
        "outer_radius_m": outer_radius_m,
        "fine_mesh_size_m": fine_mesh_size_m,
        "coarse_mesh_size_m": coarse_mesh_size_m,
    }
