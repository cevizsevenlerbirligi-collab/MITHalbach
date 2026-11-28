"""Generate a conservative single-cuboid GetDP magnetostatic benchmark deck.

The generated model uses a linear recoil-line law with a prescribed remanent
flux-density vector. It is a benchmark model, not a full nonlinear material law.
"""
from __future__ import annotations

import math
from pathlib import Path


MU0 = 4.0e-7 * math.pi


def _vector3(value, label, positive=False):
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise ValueError(f"{label} must contain exactly three values")
    vector = tuple(float(item) for item in value)
    if not all(math.isfinite(item) for item in vector):
        raise ValueError(f"{label} must be finite")
    if positive and any(item <= 0 for item in vector):
        raise ValueError(f"{label} values must be positive")
    return vector


def _number(value):
    number = float(value)
    if number == 0.0:
        return "0"
    return format(number, ".17g")


def write_cuboid_getdp_case(
    case_directory,
    dimensions_m=(0.01, 0.01, 0.01),
    center_m=(0.0, 0.0, 0.0),
    rotation_global_from_local=None,
    remanence_vector_T=(1.45, 0.0, 0.0),
    relative_permeability=1.0,
    air_padding_m=0.05,
    magnet_mesh_size_m=0.001,
    air_mesh_size_m=0.005,
    near_mesh_size_m=None,
    element_order=1,
    geometry_file="cuboid.geo",
    model_file="cuboid.pro",
    library_file="Lib_Magnetostatics_a_phi.pro",
):
    """Write axis-aligned cuboid geometry and a GetDP scalar-potential model.

    GetDP's official scalar-potential library evaluates B as
    -mu*grad(phi) - mu*hc. To encode the linear recoil law
    B = mu*H + Br with H=-grad(phi), this deck sets hc=-Br/mu.
    It is an effective source field, not the manufacturer's intrinsic Hci.
    """
    root = Path(case_directory).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"case_directory does not exist: {root}")
    dimensions = _vector3(dimensions_m, "dimensions_m", positive=True)
    center = _vector3(center_m, "center_m")
    if rotation_global_from_local is not None:
        if not isinstance(rotation_global_from_local, (list, tuple)) or len(rotation_global_from_local) != 3:
            raise ValueError("rotation_global_from_local must be a 3x3 identity matrix for this axis-aligned generator")
        rotation = tuple(tuple(float(value) for value in row) for row in rotation_global_from_local)
        identity = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
        if any(len(row) != 3 for row in rotation) or any(
            not math.isfinite(value) for row in rotation for value in row
        ):
            raise ValueError("rotation_global_from_local must be a finite 3x3 matrix")
        if any(abs(rotation[i][j] - identity[i][j]) > 1e-12
               for i in range(3) for j in range(3)):
            raise ValueError("This first FEM geometry generator supports axis-aligned cuboids only")
    remanence = _vector3(remanence_vector_T, "remanence_vector_T")
    if math.sqrt(sum(value * value for value in remanence)) <= 0:
        raise ValueError("remanence_vector_T must be non-zero")
    mu_r = float(relative_permeability)
    if not math.isfinite(mu_r) or mu_r <= 0:
        raise ValueError("relative_permeability must be positive and finite")
    if isinstance(air_padding_m, (int, float)):
        padding = (float(air_padding_m),) * 3
    else:
        padding = _vector3(air_padding_m, "air_padding_m", positive=True)
    if any(not math.isfinite(value) or value <= 0 for value in padding):
        raise ValueError("air_padding_m must be positive and finite")
    h_magnet = float(magnet_mesh_size_m)
    h_air = float(air_mesh_size_m)
    if not math.isfinite(h_magnet) or not math.isfinite(h_air) or h_magnet <= 0 or h_air <= 0:
        raise ValueError("mesh sizes must be positive and finite")
    if h_magnet > h_air:
        raise ValueError("magnet_mesh_size_m must be <= air_mesh_size_m")
    h_near = math.sqrt(h_magnet * h_air) if near_mesh_size_m is None else float(near_mesh_size_m)
    if not math.isfinite(h_near) or h_near < h_magnet or h_near > h_air:
        raise ValueError("near_mesh_size_m must be finite and between magnet_mesh_size_m and air_mesh_size_m")
    if element_order not in (1, 2):
        raise ValueError("element_order must be 1 or 2")
    local_box_half = max(max(dimensions) * 2.5, max(dimensions) / 2.0 + 0.015)
    near_transition = max(min(dimensions) * 1.5, 4.0 * h_magnet)
    box_thickness = max(min(dimensions), 0.01)

    names = [geometry_file, model_file, library_file]
    if any(not isinstance(name, str) or not name.strip() for name in names):
        raise ValueError("geometry_file, model_file and library_file must be non-empty")
    if any(Path(name).is_absolute() or ".." in Path(name).parts or Path(name).name != name for name in names):
        raise ValueError("geometry/model/library filenames must be safe basenames")
    if geometry_file == model_file:
        raise ValueError("geometry_file and model_file must be distinct")
    if library_file in {geometry_file, model_file}:
        raise ValueError("library_file must be distinct from generated files")

    geometry_path = root / geometry_file
    model_path = root / model_file
    half = tuple(value / 2.0 for value in dimensions)
    magnet_min = tuple(center[i] - half[i] for i in range(3))
    magnet_max = tuple(center[i] + half[i] for i in range(3))
    air_min = tuple(magnet_min[i] - padding[i] for i in range(3))
    air_max = tuple(magnet_max[i] + padding[i] for i in range(3))
    scale = max(*dimensions, *padding, 1e-12)
    # OpenCASCADE BooleanFragments expands entity bounding boxes by about 1e-7 m.
    # Selection boxes must exceed that kernel tolerance or Volume/Surface In BoundingBox
    # silently returns empty groups even though Gmsh exits successfully.
    tolerance = max(scale * 1e-4, 1e-7)

    def v(values):
        return ", ".join(_number(value) for value in values)

    geo_lines = [
        "// Generated by MITHalbach; all geometry coordinates are metres.",
        'SetFactory("OpenCASCADE");',
        f"Box(1) = {{{v(magnet_min)}, {v(dimensions)}}};",
        f"Box(2) = {{{v(air_min)}, {v(tuple(air_max[i] - air_min[i] for i in range(3)))}}};",
        "BooleanFragments{ Volume{2}; Delete; }{ Volume{1}; Delete; }",
        f"tol = {_number(tolerance)};",
        f"magnet() = Volume In BoundingBox{{{v(tuple(x - tolerance for x in magnet_min))}, {v(tuple(x + tolerance for x in magnet_max))}}};",
        "allVolumes() = Volume{:};",
        "air() = allVolumes();",
        "air() -= {magnet()};",
        'Physical Volume("Magnet", 1) = {magnet()};',
        'Physical Volume("Air", 2) = {air()};',
        "// Select only the six exterior air-box faces. Use the OCC-safe tolerance above;",
        "// signed Boundary[] subtraction retained magnet interfaces in the previous mesh.",
        f"xMinFaces() = Surface In BoundingBox{{{_number(air_min[0]-tolerance)}, {_number(air_min[1]-tolerance)}, {_number(air_min[2]-tolerance)}, {_number(air_min[0]+tolerance)}, {_number(air_max[1]+tolerance)}, {_number(air_max[2]+tolerance)}}};",
        f"xMaxFaces() = Surface In BoundingBox{{{_number(air_max[0]-tolerance)}, {_number(air_min[1]-tolerance)}, {_number(air_min[2]-tolerance)}, {_number(air_max[0]+tolerance)}, {_number(air_max[1]+tolerance)}, {_number(air_max[2]+tolerance)}}};",
        f"yMinFaces() = Surface In BoundingBox{{{_number(air_min[0]-tolerance)}, {_number(air_min[1]-tolerance)}, {_number(air_min[2]-tolerance)}, {_number(air_max[0]+tolerance)}, {_number(air_min[1]+tolerance)}, {_number(air_max[2]+tolerance)}}};",
        f"yMaxFaces() = Surface In BoundingBox{{{_number(air_min[0]-tolerance)}, {_number(air_max[1]-tolerance)}, {_number(air_min[2]-tolerance)}, {_number(air_max[0]+tolerance)}, {_number(air_max[1]+tolerance)}, {_number(air_max[2]+tolerance)}}};",
        f"zMinFaces() = Surface In BoundingBox{{{_number(air_min[0]-tolerance)}, {_number(air_min[1]-tolerance)}, {_number(air_min[2]-tolerance)}, {_number(air_max[0]+tolerance)}, {_number(air_max[1]+tolerance)}, {_number(air_min[2]+tolerance)}}};",
        f"zMaxFaces() = Surface In BoundingBox{{{_number(air_min[0]-tolerance)}, {_number(air_min[1]-tolerance)}, {_number(air_max[2]-tolerance)}, {_number(air_max[0]+tolerance)}, {_number(air_max[1]+tolerance)}, {_number(air_max[2]+tolerance)}}};",
        "outerFaces() = xMinFaces();",
        "outerFaces() += xMaxFaces();",
        "outerFaces() += yMinFaces();",
        "outerFaces() += yMaxFaces();",
        "outerFaces() += zMinFaces();",
        "outerFaces() += zMaxFaces();",
        'Physical Surface("OuterBoundary", 3) = {outerFaces()};',
        f"magXMin() = Surface In BoundingBox{{{_number(magnet_min[0]-tolerance)}, {_number(magnet_min[1]-tolerance)}, {_number(magnet_min[2]-tolerance)}, {_number(magnet_min[0]+tolerance)}, {_number(magnet_max[1]+tolerance)}, {_number(magnet_max[2]+tolerance)}}};",
        f"magXMax() = Surface In BoundingBox{{{_number(magnet_max[0]-tolerance)}, {_number(magnet_min[1]-tolerance)}, {_number(magnet_min[2]-tolerance)}, {_number(magnet_max[0]+tolerance)}, {_number(magnet_max[1]+tolerance)}, {_number(magnet_max[2]+tolerance)}}};",
        f"magYMin() = Surface In BoundingBox{{{_number(magnet_min[0]-tolerance)}, {_number(magnet_min[1]-tolerance)}, {_number(magnet_min[2]-tolerance)}, {_number(magnet_max[0]+tolerance)}, {_number(magnet_min[1]+tolerance)}, {_number(magnet_max[2]+tolerance)}}};",
        f"magYMax() = Surface In BoundingBox{{{_number(magnet_min[0]-tolerance)}, {_number(magnet_max[1]-tolerance)}, {_number(magnet_min[2]-tolerance)}, {_number(magnet_max[0]+tolerance)}, {_number(magnet_max[1]+tolerance)}, {_number(magnet_max[2]+tolerance)}}};",
        f"magZMin() = Surface In BoundingBox{{{_number(magnet_min[0]-tolerance)}, {_number(magnet_min[1]-tolerance)}, {_number(magnet_min[2]-tolerance)}, {_number(magnet_max[0]+tolerance)}, {_number(magnet_max[1]+tolerance)}, {_number(magnet_min[2]+tolerance)}}};",
        f"magZMax() = Surface In BoundingBox{{{_number(magnet_min[0]-tolerance)}, {_number(magnet_min[1]-tolerance)}, {_number(magnet_max[2]-tolerance)}, {_number(magnet_max[0]+tolerance)}, {_number(magnet_max[1]+tolerance)}, {_number(magnet_max[2]+tolerance)}}};",
        "magnetFaces() = magXMin();",
        "magnetFaces() += magXMax();",
        "magnetFaces() += magYMin();",
        "magnetFaces() += magYMax();",
        "magnetFaces() += magZMin();",
        "magnetFaces() += magZMax();",
        f"Mesh.MeshSizeMin = {_number(h_magnet)};",
        f"Mesh.MeshSizeMax = {_number(h_air)};",
        "Mesh.MeshSizeFromPoints = 0;",
        "Mesh.MeshSizeExtendFromBoundary = 0;",
        "Mesh.MeshSizeFromCurvature = 0;",
        "Field[1] = Distance;",
        "Field[1].SurfacesList = {magnetFaces()};",
        "Field[1].Sampling = 100;",
        "Field[2] = Threshold;",
        "Field[2].InField = 1;",
        f"Field[2].SizeMin = {_number(h_magnet)};",
        f"Field[2].SizeMax = {_number(h_air)};",
        "Field[2].DistMin = 0.0;",
        f"Field[2].DistMax = {_number(near_transition)};",
        "Field[3] = Box;",
        f"Field[3].VIn = {_number(h_near)};",
        f"Field[3].VOut = {_number(h_air)};",
        f"Field[3].XMin = {_number(center[0]-local_box_half)};",
        f"Field[3].XMax = {_number(center[0]+local_box_half)};",
        f"Field[3].YMin = {_number(center[1]-local_box_half)};",
        f"Field[3].YMax = {_number(center[1]+local_box_half)};",
        f"Field[3].ZMin = {_number(center[2]-local_box_half)};",
        f"Field[3].ZMax = {_number(center[2]+local_box_half)};",
        f"Field[3].Thickness = {_number(box_thickness)};",
        "Field[4] = Min;",
        "Field[4].FieldsList = {2, 3};",
        "Background Field = 4;",
        f"Mesh.ElementOrder = {element_order};",
        "Mesh.Algorithm3D = 1;",
        "Mesh.MshFileVersion = 4.1;",
        "Mesh.Optimize = 1;",
    ]

    hc = tuple(-value / (MU0 * mu_r) for value in remanence)
    pro_lines = [
        "// Generated by MITHalbach. Linear recoil-line cuboid benchmark.",
        "// hc is an effective source vector chosen so B = mu*H + Br.",
        "// It is NOT the manufacturer's intrinsic coercivity Hci.",
        "modelDim = 3;",
        f"mu0 = {_number(MU0)};",
        "Group {",
        "  Vol_Mag = Region[{1, 2}];",
        "  Vol_M_Mag = Region[1];",
        "  Sur_Dir_Mag = Region[3];",
        "}",
        "Function {",
        f"  mu[Region[1]] = mu0 * {_number(mu_r)};",
        "  mu[Region[2]] = mu0;",
        f"  hc[Region[1]] = Vector[{v(hc)}];",
        "}",
        "Constraint {",
        "  { Name phi; Type Assign;",
        "    Case { { Region Sur_Dir_Mag; Value 0.; } }",
        "  }",
        "}",
        f'Include "{library_file}";',
    ]
    geometry_path.write_text("\n".join(geo_lines) + "\n", encoding="utf-8")
    model_path.write_text("\n".join(pro_lines) + "\n", encoding="utf-8")

    return {
        "evidence_status": "FEM_MODEL_DECK_GENERATED_UNEXECUTED",
        "backend": "Gmsh + GetDP",
        "geometry_file": geometry_file,
        "model_file": model_file,
        "required_external_library": library_file,
        "physical_groups": {"magnet_volume": 1, "air_volume": 2, "outer_dirichlet_surface": 3},
        "geometry_scope": "single axis-aligned cuboid in a finite rectangular air domain",
        "rotation_global_from_local": [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
        "dimensions_m": list(dimensions),
        "center_m": list(center),
        "air_bounds_m": {"min": list(air_min), "max": list(air_max)},
        "remanence_vector_T": list(remanence),
        "relative_permeability": mu_r,
        "effective_hc_vector_A_per_m": list(hc),
        "material_law": "linear recoil line: B = mu0*mu_r*H + Br",
        "outer_boundary": "scalar magnetic potential phi=0 on finite air-box boundary; domain-size sensitivity required",
        "geometry_selection_tolerance_m": tolerance,
        "mesh_sizes_m": {"magnet": h_magnet, "near_air": h_near, "far_air": h_air},
        "element_order": element_order,
        "mesh_refinement_strategy": {
            "type": "Gmsh Distance + Threshold + Box background fields",
            "distance_source": "six magnet faces",
            "size_min_m": h_magnet,
            "size_near_air_m": h_near,
            "size_far_air_m": h_air,
            "distance_transition_m": near_transition,
            "local_box_half_extent_m": local_box_half,
            "box_transition_thickness_m": box_thickness,
        },
        "assumptions": [
            "uniform prescribed remanence vector",
            "constant isotropic relative permeability",
            "no irreversible demagnetization, hysteresis, temperature dependence or anisotropy",
            "axis-aligned magnet geometry only in this generator",
        ],
        "limitations": [
            "Generated .geo/.pro files have not been executed by Gmsh/GetDP in this environment.",
            "The external library file must be supplied from the official GetDP templates.",
            "Mesh convergence and field comparison against the analytic cuboid model are still required.",
        ],
    }
