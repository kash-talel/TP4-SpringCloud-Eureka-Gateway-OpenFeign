"""Scenario complet du TP4 : rejoue toutes les etapes et produit captures/ + resultats.json.

Prerequis : eureka (8761), calcul-service (8081 et 8083), historique-service (8082) lances.
La passerelle est (re)lancee par le script, une fois par etape (profils e2, e3, e4 puis defaut).
Usage (Git Bash) : python scenario.py
"""
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT.parent / "tools"))
from swagger import Browser, repeat  # noqa: E402

CAP = ROOT / "captures"; CAP.mkdir(exist_ok=True)
LOGS = ROOT / "logs"
JARS = ROOT / "calculatrice-spring-cloud"
RES = {}
n = 0


def sh(cmd):
    return subprocess.run(["bash", "-c", f"cd '{ROOT.as_posix()}' && source ../tools/svc.sh && SVC_DIR=$PWD/logs && {cmd}"],
                          capture_output=True, text=True).stdout


def cap(name):
    global n
    n += 1
    return CAP / f"{n:02d}-{name}.png"


def traces():
    out = {}
    for port in (8081, 8083):
        f = LOGS / f"calcul{port}.log"
        out[port] = [l for l in f.read_text(encoding="utf-8", errors="ignore").splitlines()
                     if l.startswith("[calcul-service:")] if f.exists() else []
    return out


def new_traces(before):
    after = traces()
    return [l for p in (8081, 8083) for l in after[p][len(before[p]):]]


def http(url):
    try:
        urllib.request.urlopen  # noqa
        with urllib.request.urlopen(url, timeout=10) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
    except Exception as e:  # passerelle pas encore demarree
        return 0, str(e)


def restart_gateway(profile):
    sh("svc_kill_port 8888")
    args = f"--spring.profiles.active={profile}" if profile else ""
    sh(f"svc_start gateway-{profile or 'e5'} calculatrice-spring-cloud/gateway-service/target/gateway-service-0.0.1-SNAPSHOT.jar {args}")
    t = time.time()
    while time.time() - t < 120 and http("http://localhost:8888/actuator/gateway/routes")[0] != 200:
        time.sleep(1)
    if http("http://localhost:8888/actuator/gateway/routes")[0] != 200:
        raise SystemExit("passerelle : /actuator/gateway/routes ne repond pas 200")
    # laisse la passerelle recuperer l'annuaire (fetch toutes les 5 s)
    time.sleep(12)


def run(b, key, ui, method, path, params=None, body=None, definition=None, label="", shot=True):
    before = traces()
    r = b.swagger_exec(ui, method, path, params=params, body=body, definition=definition,
                       out=cap(key) if shot else None, label=label)
    time.sleep(0.4)
    r["trace"] = new_traces(before)
    r["capture"] = f"{n:02d}-{key}.png" if shot else None
    print(key, r["status"], r["body"].replace("\n", " ")[:90], r["trace"])
    return r


_snap = {}


def delta():
    """Traces apparues depuis le dernier appel."""
    global _snap
    cur = traces()
    out = [l for p in (8081, 8083) for l in cur[p][len(_snap.get(p, [])):]] if _snap else []
    _snap = cur
    return out


def rep(b, key, ui, method, path, params=None, body=None, definition=None, label=""):
    global _snap
    _snap = traces()
    out = cap(key)
    r = repeat(b, delta, ui, method, path, params=params, body=body, definition=definition, n=6, out=out, label=label)
    for x in r:
        x["capture"] = None
    r[-1]["capture"] = out.name
    print(key, [x["trace"] for x in r])
    return r


def dashboard(b, key, until=None, timeout=40):
    t0 = time.time()
    while True:
        html = b.page_shot("http://localhost:8761", cap(key) if False else ROOT / "tmp.png", full_page=False)
        m = re.search(r"<b>CALCUL-SERVICE</b>.*?UP</b> \((\d)\)", html, re.S)
        up = int(m.group(1)) if m else 0
        if until is None or up == until or time.time() - t0 > timeout:
            break
        time.sleep(1)
    out = cap(key)
    b.page_shot("http://localhost:8761", out, full_page=False)
    (ROOT / "tmp.png").unlink(missing_ok=True)
    return {"calcul_up": up, "seconds": round(time.time() - t0, 1), "capture": out.name}


def main():
    sh("svc_kill_port 8082; svc_start historique calculatrice-spring-cloud/historique-service/target/historique-service-0.0.1-SNAPSHOT.jar; svc_wait http://localhost:8082/operations 120")
    restart_gateway("e2")
    with Browser() as b:
        # ---------------- B / C : annuaire et inscriptions
        RES["dashboard_tous"] = dashboard(b, "b5-eureka-tableau-de-bord")
        RES["c4"] = run(b, "c4-swagger-8081-somme", "http://localhost:8081/swagger-ui.html", "get", "/calcul/somme", {"a": 2, "b": 3}, label="C.4 instance 8081")
        RES["c5"] = run(b, "c5-swagger-8083-produit", "http://localhost:8083/swagger-ui.html", "get", "/calcul/produit", {"a": 6, "b": 7}, label="C.5 instance 8083")
        # ---------------- C.6 : arret de l'instance 8083
        t = time.time(); sh("svc_kill_port 8083")
        RES["c6_arret"] = dashboard(b, "c6-eureka-apres-arret-8083", until=1, timeout=40)
        RES["c6_arret"]["seconds"] = round(time.time() - t, 1)
        t = time.time(); sh("svc_start calcul8083 calculatrice-spring-cloud/calcul-service/target/calcul-service-0.0.1-SNAPSHOT.jar --server.port=8083; svc_wait 'http://localhost:8083/calcul/somme?a=0&b=0' 120")
        RES["c6_relance"] = dashboard(b, "c6-eureka-apres-relance-8083", until=2, timeout=40)
        RES["c6_relance"]["seconds"] = round(time.time() - t, 1)
        time.sleep(8)  # historique-service doit voir a nouveau 8083 (fetch 5 s + cache LB 5 s)

        # ---------------- D.4 : historique-service via son Swagger UI (OpenFeign + LoadBalancer)
        H = "http://localhost:8082/swagger-ui.html"
        d4 = [
            ("d4-1-post-somme", "post", "/operations", None, '{"operateur":"somme","a":8,"b":2}'),
            ("d4-2-post-produit", "post", "/operations", None, '{"operateur":"produit","a":6,"b":7}'),
            ("d4-3-post-division", "post", "/operations", None, '{"operateur":"division","a":7,"b":2}'),
            ("d4-4-post-division-par-0", "post", "/operations", None, '{"operateur":"division","a":7,"b":0}'),
            ("d4-5-post-racine", "post", "/operations", None, '{"operateur":"racine","a":9,"b":0}'),
            ("d4-6-get-operations", "get", "/operations", None, None),
            ("d4-7-get-operation-2", "get", "/operations/{id}", {"id": 2}, None),
        ]
        RES["d4"] = [run(b, k, H, m, p, prm, bd, label=f"D.4 requete {i}") for i, (k, m, p, prm, bd) in enumerate(d4, 1)]
        RES["d1"] = rep(b, "d1-requete1-six-envois", H, "post", "/operations", body='{"operateur":"somme","a":8,"b":2}', label="D.1 six envois")

        # ---------------- E.2 : routes statiques YAML, adresses fixes
        G = "http://localhost:8888/swagger-ui.html"
        out = cap("e2-gateway-swagger-calcul"); b.header_shot(G, out, "calcul-service"); RES["e2_header_calcul"] = out.name
        out = cap("e2-gateway-swagger-historique"); b.header_shot(G, out, "historique-service"); RES["e2_header_historique"] = out.name
        RES["e2"] = [
            run(b, "e2-1-somme", G, "get", "/calcul/somme", {"a": 2, "b": 3}, definition="calcul-service", label="E.2 requete 1"),
            run(b, "e2-2-division-par-0", G, "get", "/calcul/division", {"a": 7, "b": 0}, definition="calcul-service", label="E.2 requete 2"),
            run(b, "e2-3-get-operations", G, "get", "/operations", definition="historique-service", label="E.2 requete 3"),
            run(b, "e2-4-post-soustraction", G, "post", "/operations", body='{"operateur":"soustraction","a":10,"b":4}', definition="historique-service", label="E.2 requete 4"),
            run(b, "e2-5-somme-detail", G, "get", "/calcul/somme/detail", {"a": 2, "b": 3}, definition="calcul-service", label="E.2 requete 5"),
        ]
        out = cap("e2-6-bonjour-navigateur"); b.page_shot("http://localhost:8888/bonjour", out, full_page=False)
        RES["e2"].append({"status": str(http("http://localhost:8888/bonjour")[0]), "body": http("http://localhost:8888/bonjour")[1], "capture": out.name, "trace": []})
        RES["e2_repete"] = rep(b, "e2-requete1-six-clics", G, "get", "/calcul/somme", {"a": 2, "b": 3}, definition="calcul-service", label="E.2 six clics")

        # ---------------- E.3 : lb://
        restart_gateway("e3")
        RES["e3_repete"] = rep(b, "e3-requete1-six-clics", G, "get", "/calcul/somme", {"a": 2, "b": 3}, definition="calcul-service", label="E.3 six clics")

        # ---------------- E.4 : routes Java
        restart_gateway("e4")
        out = cap("e4-actuator-routes-java"); b.page_shot("http://localhost:8888/actuator/gateway/routes", out, full_page=True)
        RES["e4_routes"] = out.name
        RES["e4"] = [
            run(b, "e4-1-somme", G, "get", "/calcul/somme", {"a": 2, "b": 3}, definition="calcul-service", label="E.4 requete 1"),
            run(b, "e4-2-division-par-0", G, "get", "/calcul/division", {"a": 7, "b": 0}, definition="calcul-service", label="E.4 requete 2", shot=False),
            run(b, "e4-3-get-operations", G, "get", "/operations", definition="historique-service", label="E.4 requete 3", shot=False),
            run(b, "e4-4-post-soustraction", G, "post", "/operations", body='{"operateur":"soustraction","a":10,"b":4}', definition="historique-service", label="E.4 requete 4"),
            run(b, "e4-5-somme-detail", G, "get", "/calcul/somme/detail", {"a": 2, "b": 3}, definition="calcul-service", label="E.4 requete 5", shot=False),
        ]
        RES["e4"].append({"status": str(http("http://localhost:8888/bonjour")[0]), "trace": []})

        # ---------------- E.5 : routes dynamiques (configuration finale)
        restart_gateway(None)
        out = cap("e5-gateway-swagger-calcul"); b.header_shot(G, out, "calcul-service"); RES["e5_header_calcul"] = out.name
        out = cap("e5-gateway-swagger-historique"); b.header_shot(G, out, "historique-service"); RES["e5_header_historique"] = out.name
        RES["e5"] = [
            run(b, "e5-1-somme", G, "get", "/calcul/somme", {"a": 2, "b": 3}, definition="calcul-service", label="E.5 requete 1"),
            run(b, "e5-2-produit-chemin", G, "get", "/calcul/produit/{a}/{b}", {"a": 6, "b": 7}, definition="calcul-service", label="E.5 requete 2"),
            run(b, "e5-3-get-operations", G, "get", "/operations", definition="historique-service", label="E.5 requete 3"),
            run(b, "e5-4-post-somme", G, "post", "/operations", body='{"operateur":"somme","a":1,"b":1}', definition="historique-service", label="E.5 requete 4"),
        ]
        out = cap("e5-5-ancienne-uri-navigateur"); b.page_shot("http://localhost:8888/calcul/somme?a=2&b=3", out, full_page=False)
        s5 = http("http://localhost:8888/calcul/somme?a=2&b=3")
        RES["e5"].append({"status": str(s5[0]), "body": s5[1], "capture": out.name, "trace": []})
        out = cap("e5-6-gateway-service-actuator-routes"); b.page_shot("http://localhost:8888/gateway-service/actuator/gateway/routes", out, full_page=True)
        s6 = http("http://localhost:8888/gateway-service/actuator/gateway/routes")
        RES["e5"].append({"status": str(s6[0]), "body": s6[1], "capture": out.name, "trace": []})
        out = cap("e5-actuator-routes-dynamiques"); b.page_shot("http://localhost:8888/actuator/gateway/routes", out, full_page=True)
        RES["e5_routes"] = {"capture": out.name, "ids": re.findall(r'"route_id":"([^"]+)"', http("http://localhost:8888/actuator/gateway/routes")[1])}
        # arret d'historique-service : sa route disparait
        sh("svc_kill_port 8082"); t = time.time()
        while time.time() - t < 60:
            ids = re.findall(r'"route_id":"([^"]+)"', http("http://localhost:8888/actuator/gateway/routes")[1])
            if not any("HISTORIQUE" in i for i in ids):
                break
            time.sleep(1)
        out = cap("e5-routes-sans-historique"); b.page_shot("http://localhost:8888/actuator/gateway/routes", out, full_page=True)
        RES["e5_sans_historique"] = {"capture": out.name, "ids": ids, "seconds": round(time.time() - t, 1)}
        sh("svc_start historique calculatrice-spring-cloud/historique-service/target/historique-service-0.0.1-SNAPSHOT.jar; svc_wait http://localhost:8082/operations 120")
        t = time.time()
        while time.time() - t < 60:
            ids = re.findall(r'"route_id":"([^"]+)"', http("http://localhost:8888/actuator/gateway/routes")[1])
            if any("HISTORIQUE" in i for i in ids):
                break
            time.sleep(1)
        RES["e5_retour_historique"] = {"ids": ids, "seconds": round(time.time() - t, 1)}
        RES["dashboard_final"] = dashboard(b, "eureka-final-trois-services")

    (ROOT / "resultats.json").write_text(json.dumps(RES, ensure_ascii=False, indent=2), encoding="utf-8")
    print("OK")


if __name__ == "__main__":
    main()
