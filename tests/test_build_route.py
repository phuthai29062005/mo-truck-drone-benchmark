import json

from truck_drone import model
from truck_drone.prism.decoder import Decoder


def show(route):
    for s in route["segments"]:
        if s["type"] == "drone":
            print("  drone:", s["from"], "->", s["drone_customer"], "->", s["to"])
        else:
            print("  xe tai:", s["from"], "->", s["to"])


f = open("instances/R101_A.json")
instance = json.load(f)
f.close()
decoder = Decoder(model.Problem(instance))
print("Bien the A, khach 53, 27, 65, 64:")
show(decoder.build_route(1, [53, 27, 65, 64]))

f = open("instances/R101_B.json")
instance = json.load(f)
f.close()
decoder = Decoder(model.Problem(instance))
print("Bien the B, khach 3 bat buoc drone, khach 1 qua xa de ha canh:")
show(decoder.build_route(1, [3, 1]))
