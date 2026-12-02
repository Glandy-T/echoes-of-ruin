"""Level 2 and Level 3 source data for the city/industrial sandbox.

Coordinates use metres, with +X east, +Y north and +Z up.  The district is
read from the outer city towards the basin, so its southern edge is the outer
defence side and its northern edge is the inner isolation wall.
"""

from __future__ import annotations

from math import hypot
from typing import Any


def _rectangle(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
    """Return a counter-clockwise local XY rectangle."""
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def _area(polygon: list[list[float]]) -> float:
    """Return a simple polygon's absolute area in square metres."""
    return abs(
        sum(
            polygon[index][0] * polygon[(index + 1) % len(polygon)][1]
            - polygon[(index + 1) % len(polygon)][0] * polygon[index][1]
            for index in range(len(polygon))
        )
        / 2.0
    )


def _rail_length(points: list[list[float]]) -> float:
    return sum(
        hypot(points[index + 1][0] - points[index][0], points[index + 1][1] - points[index][1])
        for index in range(len(points) - 1)
    )


def _zone(
    zone_id: str,
    name: str,
    color: str,
    polygon: list[list[float]],
    target_km2: float,
) -> dict[str, Any]:
    actual_km2 = _area(polygon) / 1_000_000.0
    if abs(actual_km2 - target_km2) > 0.000001:
        raise ValueError(f"{zone_id} is {actual_km2:.6f} km², expected {target_km2:.6f} km²")
    return {
        "id": zone_id,
        "name": name,
        "color": color,
        "polygon": polygon,
        "z": 0,
        "target_km2": target_km2,
        "actual_km2": actual_km2,
    }


def _building(
    building_id: str,
    kind: str,
    center: list[float],
    size: list[float],
    color: str,
    name: str | None = None,
) -> dict[str, Any]:
    building = {"id": building_id, "kind": kind, "center": center, "size": size, "color": color}
    if name:
        building["name"] = name
    return building


def _point_strictly_inside(point: list[float], polygon: list[list[float]]) -> bool:
    """Ray casting that treats a boundary point as outside for shared edges."""
    px, py = point
    for index, current in enumerate(polygon):
        previous = polygon[index - 1]
        if abs(_orientation(previous, current, point)) < 0.000001 and min(previous[0], current[0]) <= px <= max(previous[0], current[0]) and min(previous[1], current[1]) <= py <= max(previous[1], current[1]):
            return False
    inside = False
    for index, current in enumerate(polygon):
        previous = polygon[index - 1]
        if (current[1] > py) != (previous[1] > py):
            cross_x = (previous[0] - current[0]) * (py - current[1]) / (previous[1] - current[1]) + current[0]
            if cross_x > px:
                inside = not inside
    return inside


def _orientation(a: list[float], b: list[float], c: list[float]) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _segments_properly_cross(a: list[float], b: list[float], c: list[float], d: list[float]) -> bool:
    """Only an area-creating crossing counts, so shared precinct edges are valid."""
    return _orientation(a, b, c) * _orientation(a, b, d) < 0 and _orientation(c, d, a) * _orientation(c, d, b) < 0


def _assert_non_overlapping_zones(zones: list[dict[str, Any]]) -> None:
    """Reject area overlap while allowing adjacent polygons to share an edge."""
    for index, first in enumerate(zones):
        first_polygon = first["polygon"]
        for second in zones[index + 1 :]:
            second_polygon = second["polygon"]
            has_contained_vertex = any(_point_strictly_inside(point, second_polygon) for point in first_polygon)
            has_contained_vertex = has_contained_vertex or any(_point_strictly_inside(point, first_polygon) for point in second_polygon)
            has_crossing_edge = any(
                _segments_properly_cross(first_polygon[edge], first_polygon[(edge + 1) % len(first_polygon)], second_polygon[other], second_polygon[(other + 1) % len(second_polygon)])
                for edge in range(len(first_polygon))
                for other in range(len(second_polygon))
            )
            if has_contained_vertex or has_crossing_edge:
                raise ValueError(f"functional precincts overlap: {first['id']} / {second['id']}")


def support_land(boundary, zones):
    """Exact horizontal trapezoid decomposition of unprogrammed land, in metres."""
    shapes = [boundary]+[z["polygon"] for z in zones]
    ys = sorted({p[1] for s in shapes for p in s})
    parcels = []
    for y0, y1 in zip(ys,ys[1:]):
        y=(y0+y1)/2
        def cuts(poly):
            edges=[(a,b) for a,b in zip(poly,poly[1:]+poly[:1]) if min(a[1],b[1])<y<max(a[1],b[1])]
            return sorted(edges,key=lambda edge: x_at(edge,y))
        def x_at(edge,v):
            a,b=edge
            return a[0]+(b[0]-a[0])*(v-a[1])/(b[1]-a[1])
        divisions=sorted([e for poly in shapes for e in cuts(poly)],key=lambda e:x_at(e,y))
        for a,b in zip(divisions,divisions[1:]):
            x=(x_at(a,y)+x_at(b,y))/2
            if x_at(b,y)-x_at(a,y)<.001 or not _point_strictly_inside([x,y],boundary):continue
            if any(_point_strictly_inside([x,y],z["polygon"]) for z in zones): continue
            name=("外周監視・離隔帯" if y<=0 or y>8050 else "二期予備・資材置場" if y<2400 and 5500<x<7500
                  else "送電・配管回廊" if y<3500 else "資材置場・搬送道路" if y<6400 else "防火離隔・連絡道路")
            poly=[[x_at(a,y0),y0],[x_at(b,y0),y0],[x_at(b,y1),y1],[x_at(a,y1),y1]]
            parcels.append(dict(id=f"reserve_{len(parcels)+1}",name=name,polygon=poly,area_m2=_area(poly)))
    return parcels


def crosses_box(path, b, margin=0):
    """Exact 2D slab/segment intersection against an enlarged footprint."""
    for a,end in zip(path,path[1:]):
        low,high=0.,1.
        for i in range(2):
            d=end[i]-a[i];mid=b["center"][i];r=b["size"][i]/2+margin
            if abs(d)<1.e-8:
                if abs(a[i]-mid)>r: high=-1;break
            else:
                s,t=sorted(((mid-r-a[i])/d,(mid+r-a[i])/d));low=max(low,s);high=min(high,t)
        if low<=high:return True
    return False


def build_district() -> tuple[dict[str, Any], dict[str, Any]]:
    """Build the industrial district and its accurate Phase I cryo campus.

    The target areas derive from MAP_DESIGN.md.  The campus spacing derives
    from CRYO_FACILITY_LAYOUT.md and the approved A--J hand sketch.
    """
    zones = [
        _zone("energy", "エネルギー施設", "#8b704f", [[0,0],[12000,0],[12000,500],[7200,500],[7200,1600],[5150,1600],[5150,500+1745000/5150],[0,500+1745000/5150]], 10.0),
        _zone("cryo", "休眠施設", "#7e93a2", _rectangle(5600,1600,6400,2225), 0.5),
        _zone("general_parts", "汎用部品・保守設備", "#7a7d83", [[0,900],[5100,900],[5100,1650],[5550,1650],[5550,1650+3175000/5550],[0,1650+3175000/5550]], 7.0),
        _zone("transport_equipment", "輸送設備加工", "#8a765b", [[6600,1650],[7340,1650],[7340,550],[12000,550],[12000,1650+2874000/5400],[6600,1650+2874000/5400]], 8.0),
        _zone("materials", "材料再生・半製品加工", "#7d704f", _rectangle(0, 2_375, 10_000, 3_375), 10.0),
        _zone("medical", "医療用品", "#718a8b", _rectangle(6_000, 3_375, 12_000, 3_875), 3.0),
        _zone("food", "生産用食料", "#79856e", _rectangle(0, 3_875, 9_000, 4_875), 9.0),
        _zone("consumer", "生活用品・衣料", "#887a74", _rectangle(4_000, 4_875, 8_000, 5_875), 4.0),
        _zone("logistics", "物流・大型倉庫", "#717b84", _rectangle(8_000, 4_875, 12_000, 7_875), 12.0),
        _zone("staff_residential", "職員居住区域", "#858783", _rectangle(0, 6_375, 8_000, 7_875), 12.0),
        _zone("security_gate", "工業区大門／管理・保安", "#8d7a64", _rectangle(4_000, 8_375, 8_000, 9_000), 2.5),
    ]
    _assert_non_overlapping_zones(zones)

    # Stepped land take along the inner ledge. The southern watch strip precedes energy.
    district_boundary = [[0,-85],[12000,-85],[12000,8050],[10900,8050],[10900,8300],[9650,8300],[9650,8650],[8300,8650],[8300,9000],[3450,9000],[3450,8800],[1600,8800],[1600,8300],[0,8100]]

    station_specs = [
        ("industrial_gate_station", "工業区大門", "security_gate", [6_000, 8_650, 0]),
        ("staff_residential_station", "職員居住区域", "staff_residential", [7_000, 7_100, 0]),
        ("logistics_station", "物流・大型倉庫", "logistics", [8_000, 6_000, 0]),
        ("consumer_station", "生活用品・衣料", "consumer", [7_800, 5_350, 0]),
        ("food_station", "生産用食料", "food", [8_000, 4_350, 0]),
        ("medical_station", "医療用品", "medical", [8_000, 3_625, 0]),
        ("materials_station", "材料再生・半製品加工", "materials", [6_500, 2_850, 0]),
        ("general_parts_station", "汎用部品・保守設備", "general_parts", [5490,2188,0]),
        ("transport_equipment_station", "輸送設備加工", "transport_equipment", [6680,2130,0]),
        ("cryo_station", "休眠施設駅", "cryo", [6000,1608,0]),
        ("energy_station", "エネルギー施設", "energy", [5780,1130,0]),
    ]
    # The cryo spur bends around the east side of the Phase I wall, then meets
    # the station at the management facility.  It must not cut through A--J.
    rail_points = [s[3] for s in station_specs[:8]] + [[5530,2250,0],[6450,2250,0],station_specs[8][3],
                  [6430,1640,0],[6390,1608,0],station_specs[9][3],[5920,1608,0],station_specs[10][3]]
    rail_length_m = _rail_length(rail_points)
    if not 8_000 <= rail_length_m <= 12_000:
        raise ValueError(f"employee rail length {rail_length_m:.1f} m is outside the 8–12 km brief")

    district = {
        "id": "district",
        "parent": "city",
        "name": "序章工業管理区",
        "origin_m": [-6_000, -97_000, 680],
        "axes": {"x": "east_m", "y": "north_m", "z": "up_m"},
        "boundary": district_boundary,
        "zones": zones,
        "buildings": [
            _building("energy_reactor_hall", "industrial_large", [1_700, 430, 0], [470, 260, 58], "#625847", "主変換炉棟"),
            _building("energy_switchyard", "industrial_medium", [3_300, 540, 0], [250, 170, 24], "#7a684d", "変電・切替設備"),
            _building("general_maintenance_hall", "industrial_large", [1_300, 1_380, 0], [420, 240, 36], "#575d61", "保守整備棟"),
            _building("general_parts_hall", "industrial_medium", [3_100, 1_500, 0], [250, 180, 31], "#64696b", "汎用部品棟"),
            _building("transport_assembly", "industrial_large", [9_700, 1_280, 0], [480, 280, 42], "#63594b", "輸送設備加工棟"),
            _building("materials_reclaim", "industrial_large", [1_650, 2_530, 0], [480, 300, 46], "#605848", "材料再生棟"),
            _building("materials_stock", "industrial_medium", [3_450, 2_450, 0], [270, 210, 24], "#70634c", "半製品ヤード"),
            _building("food_process", "industrial_large", [1_900, 3_980, 0], [420, 250, 34], "#5e6755", "生産用食料棟"),
            _building("medical_fabrication", "industrial_medium", [10_200, 3_250, 0], [240, 160, 29], "#536d71", "医療用品棟"),
            _building("consumer_factory", "industrial_medium", [4_550, 4_950, 0], [250, 180, 28], "#665e60", "生活用品・衣料棟"),
            _building("logistics_warehouse_a", "warehouse_large", [9_600, 6_100, 0], [500, 300, 32], "#56626b", "大型倉庫 A"),
            _building("logistics_warehouse_b", "warehouse_large", [10_650, 6_520, 0], [460, 260, 30], "#56626b", "大型倉庫 B"),
            _building("staff_housing_cluster", "residential_towers", [2_200, 7_600, 0], [780, 410, 92], "#6a6c69", "職員居住棟群"),
            _building("security_control", "security", [6_300, 8_620, 0], [140, 90, 22], "#715f51", "管理・保安棟"),
            _building("inner_wall_west", "isolation_wall", [4717,8996,0], [2534,3,31], "#3c474b", "内縁隔離壁 西"),
            _building("inner_wall_east", "isolation_wall", [7158,8996,0], [2284,3,31], "#3c474b", "内縁隔離壁 東"),
            _building("industrial_gate_leaf_west", "gate_leaf", [5_992, 8_996, 0], [16, 3, 28], "#53615c", "大門左扉"),
            _building("industrial_gate_leaf_east", "gate_leaf", [6_008, 8_996, 0], [16, 3, 28], "#53615c", "大門右扉"),
            # Secondary blocks give every rail-side precinct a legible, ordered cluster.
            # They are deliberately offset from the station/rail corridor.
            _building("energy_auxiliary_a", "industrial_medium", [720, 430, 0], [180, 120, 22], "#71664e"),
            _building("energy_auxiliary_b", "industrial_medium", [2_550, 680, 0], [160, 110, 20], "#71664e"),
            _building("general_service_a", "industrial_medium", [2_450, 1_180, 0], [180, 130, 25], "#5f6668"),
            _building("general_service_b", "industrial_medium", [4_400, 1_640, 0], [170, 120, 23], "#5f6668"),
            _building("transport_subassembly_a", "industrial_medium", [8_500, 1_260, 0], [240, 140, 27], "#6a604f"),
            _building("transport_subassembly_b", "industrial_large", [10_850, 1_680, 0], [360, 190, 35], "#6a604f"),
            _building("materials_yard_b", "industrial_medium", [3_100, 2_760, 0], [260, 150, 22], "#675f4b"),
            _building("materials_yard_c", "industrial_medium", [4_550, 2_470, 0], [220, 130, 21], "#675f4b"),
            _building("food_process_b", "industrial_medium", [3_250, 4_180, 0], [230, 150, 25], "#637056"),
            _building("food_process_c", "industrial_medium", [4_750, 4_050, 0], [190, 140, 23], "#637056"),
            # This pair of station approaches is deliberately built up on both sides.
            # The 620 m clear rail/road corridor makes the industrial density readable
            # from the stopped employee line without swallowing the player path.
            _building("food_rail_west_a", "industrial_medium", [7_420, 4_200, 0], [200, 120, 27], "#637056", "食品加工・軌道西側 A"),
            _building("food_rail_east_a", "industrial_medium", [8_580, 4_200, 0], [200, 120, 27], "#637056", "食品加工・軌道東側 A"),
            _building("medical_rail_west_a", "industrial_medium", [7_420, 3_650, 0], [180, 120, 26], "#58747a", "医療用品・軌道西側 A"),
            _building("medical_rail_east_a", "industrial_medium", [8_580, 3_650, 0], [180, 120, 26], "#58747a", "医療用品・軌道東側 A"),
            _building("medical_fabrication_b", "industrial_medium", [10_850, 3_610, 0], [180, 120, 24], "#58747a"),
            _building("consumer_factory_b", "industrial_medium", [4_750, 5_470, 0], [210, 130, 23], "#706667"),
            _building("consumer_factory_c", "industrial_medium", [5_400, 5_050, 0], [170, 120, 20], "#706667"),
            _building("logistics_warehouse_c", "warehouse_large", [9_350, 5_160, 0], [420, 240, 29], "#56626b"),
            _building("logistics_warehouse_d", "warehouse_large", [10_950, 7_100, 0], [440, 250, 30], "#56626b"),
            _building("staff_housing_a", "residential_towers", [950, 6_920, 0], [430, 260, 82], "#6a6c69"),
            _building("staff_housing_b", "residential_towers", [2_400, 7_180, 0], [390, 240, 88], "#6a6c69"),
            _building("staff_housing_c", "residential_towers", [4_200, 7_540, 0], [460, 260, 90], "#6a6c69"),
        ],
        "lines": [
            {"id": "outer_security_wall", "kind": "wall", "name": "外周防護壁／監視帯", "points": [[0,-65,0],[12000,-65,0]], "color": "#4a4e4d"},
            {"id": "industrial_spine_road", "kind": "road", "name": "工業主軸道路", "points": [[6520,-45,0],[6520,2340,0],[7850,3400,0],[7880,5870,0],[6020,8620,0]], "color": "#788083"},
            {"id": "energy_utility_corridor", "kind": "utility", "name": "送電・配管回廊", "points": [[3200,850,0],[5240,850,0],[5570,1310,0],[5570,2250,0],[6900,3300,0]], "color": "#9a8455"},
            {"id": "prologue_route", "kind": "route", "name": "序章主人公動線", "points": [[6000,1694,0],[6000,1650,0],[6000,1616,0],[5928,1616,0],[5788,1138,0],[5758,1106,0]]+
                [[5788,1138,0],[5928,1616,0]]+[[p[0]+6,p[1]+7,0] for p in reversed(rail_points[:-2])]+[[6000,8999.7,0]], "color": "#d8c071"},
        ],
        "rail": {
            "id": "employee_transport_rail",
            "name": "区域内職員輸送軌道",
            "kind": "rail",
            "spline_type": "POLY",
            "station_ids": [spec[0] for spec in station_specs],
            "points": rail_points,
            "length_m": rail_length_m,
            "color": "#b0b5ad",
        },
        "markers": [
            {"id": station_id, "kind": "station", "name": name, "zone_id": zone_id, "at": at}
            for station_id, name, zone_id, at in station_specs
        ] + [
            {"id": "energy_access_denied", "kind": "locked_access", "name": "高権限エネルギー入口", "at": [5758,1106,0]},
            {"id": "inner_rim_viewpoint", "kind": "viewpoint", "name": "内縁大門・盆地眺望", "at": [6_000, 8_999.7, 1.65]},
        ],
    }

    def add_cluster(
        prefix: str,
        kind: str,
        color: str,
        x0: float,
        y0: float,
        columns: int,
        rows: int,
        step_x: float,
        step_y: float,
        height: float,
    ) -> None:
        """Populate an orderly main-factory/annex group with a fire lane below it."""
        for row in range(rows):
            for column in range(columns):
                is_main_hall = (row + column) % 3 == 0
                width = 300 if is_main_hall else 185
                depth = 145 if is_main_hall else 95
                district["buildings"].append(
                    _building(
                        f"{prefix}_{row + 1:02d}_{column + 1:02d}",
                        kind if is_main_hall else "industrial_annex",
                        [x0 + column * step_x, y0 + row * step_y, 0],
                        [width, depth, height if is_main_hall else max(height - 10, 16)],
                        color,
                    )
                )
        district["lines"].append(
            {
                "id": f"{prefix}_fire_lane",
                "kind": "fire_lane",
                "name": f"{prefix} 防火・搬送レーン",
                "points": [[x0 - step_x / 2, y0 - step_y / 2, 0], [x0 + (columns - 0.5) * step_x, y0 - step_y / 2, 0]],
                "color": "#777b77",
            }
        )

    # The production precincts read as repeated real industrial groups instead
    # of a handful of symbolic boxes.  Each group stays clear of its rail
    # station, access road and utility corridor.
    add_cluster("energy_cluster", "industrial_large", "#71664e", 450, 145, 5, 3, 820, 260, 34)
    add_cluster("parts_cluster", "industrial_medium", "#5f6668", 430, 1_080, 5, 3, 900, 260, 31)
    add_cluster("transport_cluster", "industrial_large", "#6a604f", 7_850, 1_070, 5, 3, 820, 390, 38)
    add_cluster("materials_cluster", "industrial_large", "#675f4b", 420, 2_480, 6, 3, 900, 260, 37)
    add_cluster("food_cluster", "industrial_medium", "#637056", 450, 4_030, 6, 3, 1_080, 260, 30)
    add_cluster("medical_west_cluster", "industrial_medium", "#58747a", 6_350, 3_490, 3, 2, 360, 210, 28)
    add_cluster("medical_east_cluster", "industrial_medium", "#58747a", 8_550, 3_490, 5, 2, 670, 210, 28)
    add_cluster("consumer_cluster", "industrial_medium", "#706667", 4_300, 5_010, 4, 3, 850, 250, 26)
    add_cluster("logistics_cluster", "warehouse_large", "#56626b", 8_550, 5_120, 4, 5, 900, 560, 31)
    add_cluster("housing_cluster", "residential_towers", "#6a6c69", 480, 6_620, 6, 4, 960, 330, 82)
    add_cluster("gate_west_cluster", "security", "#715f51", 4_350, 8_510, 3, 2, 420, 180, 23)
    add_cluster("gate_east_cluster", "security", "#715f51", 6_650, 8_510, 3, 2, 420, 180, 23)

    building_width_m = 196.2
    building_depth_m = 77.8
    row_y = [80.0, 192.8, 305.6, 418.4]
    two_row_x = [139.1, 365.3]
    three_row_x = [26.0, 252.2, 478.4]
    campus_buildings: list[dict[str, Any]] = []
    for row, labels, x_origins in [
        (0, ["A", "B"], two_row_x),
        (1, ["C", "D", "E"], three_row_x),
        (2, ["F", "G", "H"], three_row_x),
        (3, ["I", "J"], two_row_x),
    ]:
        for label, x in zip(labels, x_origins):
            campus_buildings.append(
                _building(
                    f"cryo_{label.lower()}",
                    "cryo_tower",
                    [x + building_width_m / 2.0, row_y[row] + building_depth_m / 2.0, 0],
                    [building_width_m, building_depth_m, 60],
                    "#68757a",
                    f"休眠棟 {label}",
                )
            )
    campus_buildings.extend(
        [
            _building("campus_management_facility", "management_facility", [350, 22.5, 0], [65, 45, 6], "#788480", "管理施設・唯一の主人员入口"),
            _building("cryo_station_platform", "station_platform", [350, -34, 0], [70, 12, 1.2], "#8a9290", "休眠施設駅・停運ホーム"),
            # A hollow Phase II ruin beyond the eastern wall.  Four thin pieces
            # leave its interior visibly empty in the sandbox and future renders.
            _building("phase_two_shell_west", "unfinished_shell_wall", [710, 300, 0], [2, 100, 15], "#5e6261", "二期未完工空殻 西壁"),
            _building("phase_two_shell_east", "unfinished_shell_wall", [790, 300, 0], [2, 100, 15], "#5e6261", "二期未完工空殻 東壁"),
            _building("phase_two_shell_north", "unfinished_shell_wall", [750, 350, 0], [80, 2, 15], "#5e6261", "二期未完工空殻 北壁"),
            _building("phase_two_shell_south_fragment", "unfinished_shell_wall", [730, 250, 0], [38, 2, 15], "#5e6261", "二期未完工空殻 南壁残存部"),
            _building("campus_wall_west", "perimeter_wall", [0.5, 280, 0], [1, 560, 8], "#485255", "園区外周壁 西"),
            _building("campus_wall_east", "perimeter_wall", [700.1, 280, 0], [1, 560, 8], "#485255", "園区外周壁 東"),
            _building("campus_wall_north", "perimeter_wall", [350.3, 559.5, 0], [700.6, 1, 8], "#485255", "園区外周壁 北"),
            _building("campus_wall_south_west", "perimeter_wall", [158.75, 0.5, 0], [317.5, 1, 8], "#485255", "園区正面囲壁 西"),
            _building("campus_wall_south_east", "perimeter_wall", [541.55, 0.5, 0], [318.1, 1, 8], "#485255", "園区正面囲壁 東"),
        ]
    )
    campus = {
        "id": "campus",
        "parent": "district",
        "name": "一期休眠園区",
        "origin_m": [5650,1650,0],
        "axes": {"x": "east_m", "y": "north_m", "z": "up_m"},
        "boundary": _rectangle(0, 0, 700.6, 560),
        "dimensions_m": {"width": 700.6, "depth": 560, "area_km2": 0.392336},
        "layout": {
            "array": "2-3-3-2",
            "building_envelope_m": [196.2, 77.8, 60],
            "same_row_gap_m": 30,
            "front_back_gap_m": 35,
            "minimum_wall_setback_m": 25,
            "management_facility_m": [65, 45, 6],
            "front_access": "management_facility_only",
        },
        "zones": [{"id": "cryo_campus", "name": "一期休眠園区", "color": "#71878f", "polygon": _rectangle(0, 0, 700.6, 560), "z": 0, "target_km2": 0.392336, "actual_km2": 0.392336}],
        "buildings": campus_buildings,
        "lines": [
            {"id": "campus_arrival_walk", "kind": "road", "name": "駅から管理施設への到着路", "points": [[350, -34, 0], [350, 0, 0], [350, 45, 0]], "color": "#8e9186"},
            {"id": "campus_service_road", "kind": "road", "name": "園区外周サービス路", "points": [[13, 60, 0], [13, 530, 0], [687, 530, 0], [687, 60, 0]], "color": "#727c7f"},
            {"id": "campus_cross_lane_1", "kind": "fire_lane", "name": "棟間サービス路 1", "points": [[13, 175.3, 0], [687, 175.3, 0]], "color": "#727c7f"},
            {"id": "campus_cross_lane_2", "kind": "fire_lane", "name": "棟間サービス路 2", "points": [[13, 288.1, 0], [687, 288.1, 0]], "color": "#727c7f"},
            {"id": "campus_cross_lane_3", "kind": "fire_lane", "name": "棟間サービス路 3", "points": [[13, 400.9, 0], [687, 400.9, 0]], "color": "#727c7f"},
        ],
        "markers": [
            {"id": "cryo_station_platform_marker", "kind": "station", "name": "休眠施設駅", "zone_id": "cryo_campus", "at": [350, -34, 0]},
            {"id": "management_front_door", "kind": "entrance", "name": "管理施設主入口", "at": [350, 0, 0]},
        ],
    }
    district["support_parcels"]=support_land(district_boundary,zones)
    assert abs(sum(p["area_m2"] for p in district["support_parcels"])+78e6-_area(district_boundary))<.01
    district["buildings"] += [
        _building("medical_track_bay","industrial_small",[8095,3824,0],[120,88,29],"#627779","医療用品・出荷棟"),
        _building("food_track_bay","industrial_small",[7850,4020,0],[150,104,42],"#64705e","生産用食料・受入棟"),
        _building("outer_watch_screen","protection_wall",[6000,-65,0],[11990,5,18],"#505e5c"),
        _building("energy_access_hall","industrial_medium",[5700,1055,0],[118,100,22],"#666d65","エネルギー施設・高権限入口"),
        _building("energy_access_leaf","access_leaf",[5758,1105.5,0],[8,.7,5],"#364748"),
    ]
    protected=[b for b in district["buildings"] if b["kind"] in ("isolation_wall","protection_wall","gate_leaf","access_leaf") or b["id"]=="energy_access_hall"]
    paths=[rail_points]+[s["points"] for s in district["lines"] if s["kind"] in ("road","route")]
    for b in district["buildings"]:
        if b in protected or any(crosses_box(p,b,8) for p in paths):continue
        if any(all(abs(b["center"][i]-a["center"][i])<(b["size"][i]+a["size"][i])/2+3 for i in range(2)) for a in protected):continue
        protected.append(b)
    district["buildings"]=protected
    # Elevated service links cast a physical skyline across the line. Tracks,
    # roads and the pedestrian route retain over five metres of clearance.
    for label,cx,cy in [("medical",8000,4035),("food",8000,4900),("logistics",8000,6480)]:
        district["buildings"].append(_building(label+"_transfer","utility_bridge",[cx,cy,5.8],[116,8,5.8],"#616b68"))
        for side,dx in [("w",-55),("e",55)]:
            district["buildings"].append(_building(label+"_pier_"+side,"utility_pier",[cx+dx,cy,0],[3,6,5.8],"#566260"))
    # Close-range station front: ten grouped channels are part of the single
    # management building, not an extra free-standing campus gate.
    admin=next(b for b in campus_buildings if b["kind"]=="management_facility")
    admin["front_channels"]=dict(count=10,span_m=53,face="south",clear_height_m=3.4)
    return district, campus
