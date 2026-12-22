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
    """Return a conformal structured-polar Gmsh geometry for the complete CMG section.

    Every radial layer uses the union of all PM/tooth angular boundaries. Curves
    are shared explicitly between adjacent cells, avoiding Boolean-fragment
    ambiguity and ensuring a conformal material interface mesh.
    """
    if not isinstance(benchmark, dict):
        raise ValueError("benchmark must be a dictionary")
    if not (0.0 < fine_mesh_size_m < coarse_mesh_size_m < outer_radius_m):
        raise ValueError("mesh sizes and outer radius are inconsistent")
    g, t = benchmark["geometry_m"], benchmark["topology"]
    radii = [
        0.0,
        float(g["shaft_outer_radius"]),
        float(g["inner_back_iron_outer_radius"]),
        float(g["inner_pm_outer_radius"]),
        float(g["inner_airgap_outer_radius"]),
        float(g["modulator_outer_radius"]),
        float(g["outer_airgap_outer_radius"]),
        float(g["outer_pm_outer_radius"]),
        float(g["outer_back_iron_outer_radius"]),
        float(outer_radius_m),
    ]
    if any(radii[k] >= radii[k + 1] for k in range(len(radii) - 1)):
        raise ValueError("benchmark radial interfaces must be strictly ordered")
    inner_count = int(t["inner_pole_count"])
    outer_count = int(t["outer_pole_count"])
    tooth_count = int(t["modulator_tooth_count"])
    if inner_count % 2 or outer_count % 2:
        raise ValueError("alternating PM polarity requires even pole counts")

    angles = [0.0]
    for count, fraction in (
        (inner_count, float(t["inner_pm_width_to_pole_pitch"])),
        (tooth_count, 1.0 - float(t["slot_span_to_pitch"])),
        (outer_count, float(t["outer_pm_width_to_pole_pitch"])),
    ):
        pitch = 2.0 * math.pi / count
        half_width = 0.5 * fraction * pitch
        for j in range(count):
            center = j * pitch
            for edge in (center - half_width, center + half_width):
                value = edge % (2.0 * math.pi)
                if value > 1e-10 and abs(value - 2.0 * math.pi) > 1e-10:
                    angles.append(value)
    angles.sort()
    unique_angles = []
    for value in angles:
        if not unique_angles or value - unique_angles[-1] > 1e-9:
            unique_angles.append(value)
    angles = unique_angles
    ntheta = len(angles)
    if ntheta < 8:
        raise ValueError("angular partition is unexpectedly sparse")

    def sector_index(theta: float, count: int, width_fraction: float) -> int | None:
        pitch = 2.0 * math.pi / count
        nearest = int(round((theta % (2.0 * math.pi)) / pitch)) % count
        delta = (theta - nearest * pitch + math.pi) % (2.0 * math.pi) - math.pi
        return nearest if abs(delta) <= 0.5 * width_fraction * pitch + 1e-9 else None

    groups: dict[str, list[int]] = {
        "Shaft": [], "InnerBackIron": [], "InnerAirGap": [],
        "OuterAirGap": [], "OuterBackIron": [], "OuterAir": [],
    }
    group_tags = {
        "Shaft": 100, "InnerBackIron": 101, "InnerAirGap": 102,
        "OuterAirGap": 103, "OuterBackIron": 104, "OuterAir": 105,
    }
    for j in range(inner_count):
        groups[f"InnerPM{j:02d}"] = []
        groups.setdefault("InnerPMSlots", [])
        group_tags[f"InnerPM{j:02d}"] = 200 + j
    group_tags["InnerPMSlots"] = 220
    for j in range(tooth_count):
        groups[f"ModulatorTooth{j:02d}"] = []
        groups.setdefault("ModulatorSlots", [])
        group_tags[f"ModulatorTooth{j:02d}"] = 300 + j
    group_tags["ModulatorSlots"] = 320
    for j in range(outer_count):
        groups[f"OuterPM{j:02d}"] = []
        groups.setdefault("OuterPMSlots", [])
        group_tags[f"OuterPM{j:02d}"] = 400 + j
    group_tags["OuterPMSlots"] = 420

    lines = [
        "// Conformal structured-polar 2D CMG geometry; all lengths in metres.",
        f"hFine = {fine_mesh_size_m:.16g};",
        f"hCoarse = {coarse_mesh_size_m:.16g};",
        "Mesh.MeshSizeMin = hFine;",
        "Mesh.MeshSizeMax = hCoarse;",
        "Mesh.MeshSizeFromCurvature = 16;",
        "Mesh.MeshSizeExtendFromBoundary = 1;",
        "Point(1) = {0, 0, 0, hFine};",
    ]
    point_tag = 2
    points: dict[tuple[int, int], int] = {}
    fine_rings = {2, 3, 4, 5, 6, 7}
    for k in range(1, len(radii)):
        h = "hFine" if k in fine_rings else "hCoarse"
        for j, theta in enumerate(angles):
            x, y = radii[k] * math.cos(theta), radii[k] * math.sin(theta)
            lines.append(
                f"Point({point_tag}) = {{{x:.16g}, {y:.16g}, 0, {h}}};"
            )
            points[(k, j)] = point_tag
            point_tag += 1

    curve_tag = 1
    radial_lines: dict[tuple[int, int], int] = {}
    for k in range(len(radii) - 1):
        for j in range(ntheta):
            start = 1 if k == 0 else points[(k, j)]
            end = points[(k + 1, j)]
            lines.append(f"Line({curve_tag}) = {{{start}, {end}}};")
            radial_lines[(k, j)] = curve_tag
            curve_tag += 1

    arcs: dict[tuple[int, int], int] = {}
    for k in range(1, len(radii)):
        for j in range(ntheta):
            p_start = points[(k, j)]
            p_end = points[(k, (j + 1) % ntheta)]
            lines.append(
                f"Circle({curve_tag}) = {{{p_start}, 1, {p_end}}};"
            )
            arcs[(k, j)] = curve_tag
            curve_tag += 1

    surface_tag, loop_tag = 1000, 1
    outer_boundary_curves = [arcs[(len(radii) - 1, j)] for j in range(ntheta)]
    for layer in range(len(radii) - 1):
        for j in range(ntheta):
            next_j = (j + 1) % ntheta
            if layer == 0:
                loop_curves = [
                    radial_lines[(layer, j)],
                    arcs[(layer + 1, j)],
                    -radial_lines[(layer, next_j)],
                ]
            else:
                loop_curves = [
                    radial_lines[(layer, j)],
                    arcs[(layer + 1, j)],
                    -radial_lines[(layer, next_j)],
                    -arcs[(layer, j)],
                ]
            lines.append(
                f"Curve Loop({loop_tag}) = {{{', '.join(map(str, loop_curves))}}};"
            )
            lines.append(f"Plane Surface({surface_tag}) = {{{loop_tag}}};")

            theta0 = angles[j]
            theta1 = angles[next_j] if next_j > j else angles[0] + 2.0 * math.pi
            theta_mid = 0.5 * (theta0 + theta1)
            if layer == 0:
                group = "Shaft"
            elif layer == 1:
                group = "InnerBackIron"
            elif layer == 2:
                magnet = sector_index(
                    theta_mid, inner_count,
                    float(t["inner_pm_width_to_pole_pitch"]),
                )
                group = f"InnerPM{magnet:02d}" if magnet is not None else "InnerPMSlots"
            elif layer == 3:
                group = "InnerAirGap"
            elif layer == 4:
                tooth = sector_index(
                    theta_mid, tooth_count,
                    1.0 - float(t["slot_span_to_pitch"]),
                )
                group = f"ModulatorTooth{tooth:02d}" if tooth is not None else "ModulatorSlots"
            elif layer == 5:
                group = "OuterAirGap"
            elif layer == 6:
                magnet = sector_index(
                    theta_mid, outer_count,
                    float(t["outer_pm_width_to_pole_pitch"]),
                )
                group = f"OuterPM{magnet:02d}" if magnet is not None else "OuterPMSlots"
            elif layer == 7:
                group = "OuterBackIron"
            else:
                group = "OuterAir"
            groups[group].append(surface_tag)
            surface_tag += 1
            loop_tag += 1

    for name, entity_tag in group_tags.items():
        surfaces = groups[name]
        if not surfaces:
            raise ValueError(f"material group {name} contains no mesh cells")
        lines.append(
            f'Physical Surface("{name}", {entity_tag}) = '
            f'{{{", ".join(map(str, surfaces))}}};'
        )
    lines.append(
        'Physical Curve("OuterBoundary", 9000) = '
        f'{{{", ".join(map(str, outer_boundary_curves))}}};'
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
