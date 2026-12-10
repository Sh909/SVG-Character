import pytest

from chareditor.api import ApiError


def bbox(api, ref):
    return api.get_node(ref)["bbox"]


def test_create_each_shape(api):
    api.create_rect(10, 20, 30, 40, rx=2, name="r")
    api.create_ellipse(50, 50, 10, 5, name="e")
    api.create_polygon([[0, 0], [10, 0], [5, 10]], name="p")
    api.create_star(50, 50, 20, corners=6, name="s")
    api.create_path("M0 0 L10 0 L10 10 Z", name="q")
    api.create_text("Hi", 5, 50, font_size=20, bold=True, anchor="middle", name="t")
    assert bbox(api, "r") == [10, 20, 30, 40]
    assert bbox(api, "e") == [40, 45, 20, 10]
    assert bbox(api, "p") == [0, 0, 10, 10]
    assert api.get_node("s")["geometry"]["corners"] == 6
    assert api.get_node("q")["geometry"]["d"].startswith("M")
    text = api.get_node("t")["geometry"]
    assert (text["font_size"], text["font_weight"], text["anchor"]) == (20, 700, "middle")
    assert [c["name"] for c in api.get_summary()["nodes"][0]["children"]] == list("repsqt")


@pytest.mark.parametrize(
    ("method", "args"),
    [
        ("create_rect", (0, 0, 0, 5)),
        ("create_ellipse", (0, 0, 5, -1)),
        ("create_polygon", ([[0, 0], [1, 1]],)),
        ("create_star", (0, 0, 5, 2)),
        ("create_path", ("",)),
    ],
)
def test_create_refuses_degenerate_shapes(api, method, args):
    with pytest.raises(ApiError):
        getattr(api, method)(*args)


def test_open_paths_have_no_fill_unless_asked(api):
    api.create_path("M0 0 L10 10", name="line")
    api.create_path("M0 0 L10 10", name="filled", style={"fill": "#00ff00"})
    assert api.get_node("line")["style"]["fill"] == "none"
    assert api.get_node("filled")["style"]["fill"].startswith("#00ff00")


def test_creating_in_a_transformed_group_keeps_page_coordinates(api):
    api.create_rect(0, 0, 10, 10, name="seed")
    api.group(["seed"], name="g")
    api.transform(["g"], rotate=90, about=[0, 0])
    api.transform(["g"], translate=[100, 0])
    api.create_rect(20, 30, 10, 10, name="inside", parent="g")
    assert bbox(api, "inside") == [20, 30, 10, 10]
    assert api.get_node("inside")["parent"] == api.get_node("g")["id"]


def test_parent_must_hold_objects(api):
    api.create_rect(0, 0, 9, 9, name="r")
    with pytest.raises(ApiError, match="hold objects"):
        api.create_rect(0, 0, 9, 9, parent="r")


def test_new_layer_receives_new_objects(api):
    layer = api.add_layer("Top")
    created = api.create_rect(0, 0, 9, 9)
    assert created["parent"] == layer["id"]


def test_set_style_also_inside_groups(api):
    api.create_rect(0, 0, 9, 9, name="a")
    api.create_rect(0, 0, 9, 9, name="b")
    api.group(["a"], name="g")
    api.set_style(
        ["g", "b"],
        {"fill": "none", "stroke": "#102030", "stroke_width": 3, "stroke_linecap": "round"},
    )
    style = api.get_node("a")["style"]
    assert style["fill"] == "none"
    assert style["stroke"].startswith("#102030")
    assert (style["stroke_width"], style["stroke_linecap"]) == (3, "round")
    assert api.get_node("b")["style"]["fill"] == "none"


def test_set_style_gradient(api):
    api.create_rect(0, 0, 9, 9, name="a")
    gradient = {"type": "linear", "x1": 0, "x2": 9, "stops": [[0, "#ffffff"], [1, "#000000"]]}
    api.set_style(["a"], {"fill": gradient})
    fill = api.get_node("a")["style"]["fill"]
    assert fill["type"] == "linear" and len(fill["stops"]) == 2


@pytest.mark.parametrize(
    "style",
    [
        {"fill": "red-ish"},
        {"fill": {"type": "linear", "stops": [["a", 1]]}},
        {"opacity": 2},
        {"stroke_width": -1},
        {"stroke_linecap": "pointy"},
        {"glow": 1},
        {},
    ],
)
def test_set_style_rejects_bad_values(api, style):
    api.create_rect(0, 0, 9, 9, name="a")
    with pytest.raises(ApiError):
        api.set_style(["a"], style)


def test_set_geometry(api):
    api.create_rect(0, 0, 9, 9, name="r")
    api.set_geometry("r", {"width": 50, "rx": 2})
    assert api.get_node("r")["geometry"]["width"] == 50
    api.create_path("M0 0 L1 1", name="p")
    api.set_geometry("p", {"d": "M0 0 L5 5"})
    assert bbox(api, "p") == [0, 0, 5, 5]
    api.create_polygon([[0, 0], [1, 0], [0, 1]], name="tri")
    api.set_geometry("tri", {"points": [[0, 0], [8, 0], [0, 8]]})
    assert bbox(api, "tri") == [0, 0, 8, 8]
    api.create_text("a", 0, 10, name="t")
    api.set_geometry("t", {"text": "bb", "anchor": "end"})
    assert api.get_node("t")["geometry"]["text"] == "bb"
    with pytest.raises(ApiError, match="no field"):
        api.set_geometry("r", {"cx": 1})


def test_set_node(api):
    api.create_rect(0, 0, 10, 10, name="r")
    api.set_node("r", name="s", visible=False, locked=True)
    node = api.get_node("s")
    assert (node["visible"], node["locked"]) == (False, True)


def test_pivot_is_in_page_coordinates(api):
    api.create_rect(0, 0, 10, 10, name="r")
    api.group(["r"], name="g")
    api.transform(["g"], rotate=45, about=[0, 0])
    api.set_node("g", pivot=[30, 40])
    assert api.get_node("g")["pivot"] == [30, 40]
    api.set_node("g", pivot="center")
    assert "pivot" not in api.get_node("g")
    layer = api.get_summary()["nodes"][0]["id"]
    with pytest.raises(ApiError, match="no pivot"):
        api.set_node(layer, pivot=[0, 0])


def test_transform(api):
    api.create_rect(0, 0, 10, 10, name="r")
    api.transform(["r"], translate=[5, 6])
    assert bbox(api, "r") == [5, 6, 10, 10]
    api.transform(["r"], scale=2)  # around its centre
    assert bbox(api, "r") == [0, 1, 20, 20]
    api.transform(["r"], scale=[0.5, 1], about=[0, 0])
    assert bbox(api, "r") == [0, 1, 10, 20]
    api.transform(["r"], rotate=90, about=[0, 0])
    assert bbox(api, "r") == [-21, 0, 20, 10]
    with pytest.raises(ApiError):
        api.transform(["r"])
    with pytest.raises(ApiError):
        api.transform(["r"], scale=0)


def test_transform_several_uses_their_common_center(api):
    api.create_rect(0, 0, 10, 10, name="a")
    api.create_rect(30, 0, 10, 10, name="b")
    api.transform(["a", "b"], rotate=180)
    assert bbox(api, "a") == [30, 0, 10, 10]
    assert bbox(api, "b") == [0, 0, 10, 10]


def test_delete_and_undo(api):
    api.create_rect(0, 0, 9, 9, name="r")
    assert api.delete(["r"])["deleted"]
    with pytest.raises(ApiError):
        api.get_node("r")
    api.undo()
    assert api.get_node("r")


def test_duplicate_names_follow_refs_not_paint_order(api):
    api.create_rect(0, 0, 9, 9, name="low")
    api.create_rect(0, 0, 9, 9, name="high")
    created = api.duplicate(["high", "low"], names=["high2", "low2"])["created"]
    assert {c["name"] for c in created} == {"high2", "low2"}
    order = [c["name"] for c in api.get_summary()["nodes"][0]["children"]]
    assert order == ["low", "low2", "high", "high2"]
    with pytest.raises(ApiError, match="one name per"):
        api.duplicate(["low"], names=["a", "b"])


def test_reorder(api):
    for name in "abc":
        api.create_rect(0, 0, 9, 9, name=name)

    def order():
        return "".join(c["name"] for c in api.get_summary()["nodes"][0]["children"])

    api.reorder(["a"], "front")
    assert order() == "bca"
    api.reorder(["a"], "back")
    assert order() == "abc"
    api.reorder(["a"], "raise")
    assert order() == "bac"
    api.reorder(["a"], "lower")
    assert order() == "abc"
    with pytest.raises(ApiError):
        api.reorder(["a"], "sideways")


def test_group_ungroup_is_one_undo_step_each(api):
    api.create_rect(0, 0, 9, 9, name="a")
    api.create_rect(5, 5, 9, 9, name="b")
    assert api.group(["a", "b"], name="g")["name"] == "g"
    assert len(api.get_node("g")["children"]) == 2
    api.undo()
    with pytest.raises(ApiError):
        api.get_node("g")
    api.redo()
    assert len(api.ungroup(["g"])["children"]) == 2
    with pytest.raises(ApiError):
        api.get_node("g")


def test_reparent_keeps_the_page_position(api):
    api.create_rect(0, 0, 9, 9, name="seed")
    api.group(["seed"], name="g")
    api.transform(["g"], translate=[50, 50])
    api.create_rect(1, 2, 9, 9, name="r")
    api.reparent(["r"], "g")
    assert api.get_node("r")["parent"] == api.get_node("g")["id"]
    assert bbox(api, "r") == [1, 2, 9, 9]


def test_boolean_and_to_path(api):
    api.create_rect(0, 0, 10, 10, name="a")
    api.create_rect(5, 0, 10, 10, name="b")
    result = api.boolean(["a", "b"], "union")["result"]
    assert bbox(api, result[0]) == [0, 0, 15, 10]
    with pytest.raises(ApiError):
        api.boolean([result[0]], "merge")
    api.create_rect(0, 0, 5, 5, name="c")
    api.to_path(["c"])
    assert api.get_node("c")["type"] == "path"


def test_align_and_distribute(api):
    api.create_rect(0, 0, 10, 10, name="a")
    api.create_rect(20, 40, 10, 10, name="b")
    api.create_rect(90, 5, 10, 10, name="c")
    api.align(["a", "b", "c"], "y", "start", to="first")
    assert [bbox(api, n)[1] for n in "abc"] == [0, 0, 0]
    api.distribute(["a", "b", "c"], "x")
    assert bbox(api, "b")[0] == 45
    api.align(["a"], "x", "center", to="page")
    assert bbox(api, "a")[0] == 95
    with pytest.raises(ApiError):
        api.align(["a"], "z")
    with pytest.raises(ApiError):
        api.align(["a"], "x", "middle")


def test_clip_works_with_the_clip_below_and_on_another_layer(api):
    api.create_rect(0, 0, 10, 10, name="shape")
    api.add_layer("Top")
    api.create_rect(0, 0, 50, 50, name="target")
    api.set_clip(["target"], "shape")
    assert api.get_node("target")["has_clip"] is True
    with pytest.raises(ApiError):
        api.get_node("shape")  # consumed
    api.undo()
    assert api.get_node("shape")
    assert api.get_node("target")["has_clip"] is False


def test_clip_errors_and_release(api):
    api.create_rect(0, 0, 10, 10, name="a")
    api.create_rect(0, 0, 10, 10, name="b")
    with pytest.raises(ApiError, match="itself"):
        api.set_clip(["a"], "a")
    with pytest.raises(ApiError, match="kind"):
        api.set_clip(["a"], "b", kind="stencil")
    api.set_clip(["a"], "b", kind="mask")
    assert api.get_node("a")["has_mask"] is True
    api.release_clip(["a"], kind="mask")
    assert api.get_node("a")["has_mask"] is False
    assert len(api.get_summary()["nodes"][0]["children"]) == 2
