from build123d import Box, Cylinder, Compound, Pos
# Local geometry; instances carry placement and membership separately.
base = Box($width, 20, 5)
pulley = Cylinder(5, 10)
show(base, "base_shape")
show(pulley, "pulley_shape")
result = Compound(children=[base.moved(Pos(0,0,0)), pulley.moved(Pos(0,0,10)), pulley.moved(Pos(40,0,10))])
show(result, "mechanism")
assembly_spec = {
    "schema": "cad-assembly/1", "id": "BeltDemo",
    "components": {
        "Support": {"object": "base_shape", "kind": "printed", "description": "Synthetic support"},
        "Pulley": {"object": "pulley_shape", "kind": "purchased", "supplier": "Synthetic example; select real hardware"}
    },
    "groups": ["Base", "Driver", "Driven"], "ground": "Base",
    "instances": [
        {"id":"support","component":"Support","group":"Base"},
        {"id":"driver","component":"Pulley","group":"Driver","placement":{"pos":[0,0,10],"quat":[0,0,0,1]}},
        {"id":"driven","component":"Pulley","group":"Driven","placement":{"pos":[40,0,10],"quat":[0,0,0,1]}}
    ],
    "joints": [
        {"name":"DriverPivot","type":"Revolute","part1":"Base","part2":"Driver",
         "placement1":{"pos":[0,0,10],"quat":[0,0,0,1]},"placement2":{"pos":[0,0,10],"quat":[0,0,0,1]}},
        {"name":"DrivenPivot","type":"Revolute","part1":"Base","part2":"Driven",
         "placement1":{"pos":[40,0,10],"quat":[0,0,0,1]},"placement2":{"pos":[40,0,10],"quat":[0,0,0,1]}},
        {"name":"Belt","type":"Belt","part1":"Driver","part2":"Driven",
         "placement1":{"pos":[0,0,10],"quat":[0,0,0,1]},"placement2":{"pos":[40,0,10],"quat":[0,0,0,1]},
         "radius1":5,"radius2":5}
    ]
}
