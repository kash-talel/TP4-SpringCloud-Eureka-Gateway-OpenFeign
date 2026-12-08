"""Genere README.md a partir de resultats.json (produit par scenario.py)."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).parent
R = json.loads((ROOT / "resultats.json").read_text(encoding="utf-8"))
CAPS = sorted(p.name for p in (ROOT / "captures").glob("*.png"))


def cap(prefix_or_name):
    for c in CAPS:
        if c == prefix_or_name or re.sub(r"^\d+-", "", c).startswith(prefix_or_name):
            return c
    raise KeyError(prefix_or_name)


def img(name, alt=""):
    return f"![{alt or name}](captures/{name})"


def det(title, names):
    body = "\n\n".join(img(n) for n in names)
    return f"<details>\n<summary><b>📸 {title}</b></summary>\n\n{body}\n\n</details>\n"


def one_line(s, n=110):
    s = re.sub(r"\s+", " ", (s or "").strip())
    s = s.replace("|", "\\|")
    return (s[: n - 1] + "…") if len(s) > n else s


def inst(r):
    ports = sorted({re.search(r"calcul-service:(\d+)", t).group(1) for t in r.get("trace", [])})
    return ", ".join(ports) if ports else "—"


def loc(r):
    m = re.search(r"location:\s*(\S+)", r.get("headers", ""), re.I)
    return m.group(1) if m else ""


def table(rows, reqs, extra_col=None):
    out = ["| N° | Requête | Statut | Réponse obtenue | Instance de calcul-service (trace) |", "|---|---|---|---|---|"]
    for i, (req, r) in enumerate(zip(reqs, rows), 1):
        body = one_line(r.get("body", ""))
        l = loc(r)
        if l:
            body += f" ; `Location: {l}`"
        out.append(f"| {i} | {req} | **{r.get('status')}** | `{body}` | {inst(r)} |" if body and not l else
                   f"| {i} | {req} | **{r.get('status')}** | {('`'+one_line(r.get('body',''))+'`') if r.get('body') else 'vide'}{(' ; `Location: '+l+'`') if l else ''} | {inst(r)} |")
    return "\n".join(out)


def seq(rows):
    return " → ".join(inst(r) for r in rows)


d4_reqs = ['`POST /operations` `{"operateur":"somme","a":8,"b":2}`', '`POST /operations` `{"operateur":"produit","a":6,"b":7}`',
           '`POST /operations` `{"operateur":"division","a":7,"b":2}`', '`POST /operations` `{"operateur":"division","a":7,"b":0}`',
           '`POST /operations` `{"operateur":"racine","a":9,"b":0}`', '`GET /operations`', '`GET /operations/2`']
e2_reqs = ['`GET /calcul/somme?a=2&b=3`', '`GET /calcul/division?a=7&b=0`', '`GET /operations`',
           '`POST /operations` `{"operateur":"soustraction","a":10,"b":4}`', '`GET /calcul/somme/detail?a=2&b=3`', '`GET /bonjour` (navigateur)']
e5_reqs = ['`GET /calcul-service/calcul/somme?a=2&b=3`', '`GET /calcul-service/calcul/produit/6/7`', '`GET /historique-service/operations`',
           '`POST /historique-service/operations` `{"operateur":"somme","a":1,"b":1}`', '`GET /calcul/somme?a=2&b=3` (navigateur)',
           '`GET /gateway-service/actuator/gateway/routes` (navigateur)']

d2 = (ROOT / "d2-resultat.txt").read_text(encoding="utf-8")
consoles = (ROOT / "consoles.txt").read_text(encoding="utf-8") if (ROOT / "consoles.txt").exists() else ""

e4_status = " / ".join(r.get("status", "") for r in R["e4"])
e2_status = " / ".join(r.get("status", "") for r in R["e2"])

md = f"""# TP4 Spring Cloud : Microservices « Calculatrice » avec Eureka, Gateway et OpenFeign

**Matière :** Architecture MicroServices, MPSRCC1, FSS, 2026-2027
**Étudiant :** Mahdi Ghozzi

| Outil | Version |
|---|---|
| JDK | 17 (Temurin 17.0.21) |
| Maven | 3.9.16 |
| Spring Boot | 4.0.9 |
| Spring Cloud | 2025.1.5 (Oakwood), choisi par Spring Initializr |
| springdoc-openapi | 3.0.3 (Swagger UI) |
| Lombok | version gérée par Spring Boot |

> **Captures.** Toutes les captures Swagger UI ont été prises dans un vrai navigateur (Microsoft Edge), en cliquant réellement sur *Try it out* puis *Execute*. Elles montrent la zone *Responses* : *Request URL*, *Code*, *Response body* et *Response headers*. Le bandeau sombre indique l'auteur, la date, l'heure et l'étape. La colonne « Instance » des tableaux vient des traces `[calcul-service:<port>]` lues dans les consoles des deux instances, pendant chaque requête. Les résultats bruts sont dans [`resultats.json`](resultats.json).

## Contenu du dépôt

```
calculatrice-spring-cloud/          projet parent (packaging pom)
├── pom.xml                         <modules> : les 4 microservices
├── eureka-service/                 annuaire (8761)              @EnableEurekaServer
├── calcul-service/                 calculs (8081 et 8083)       client Eureka, Swagger, Lombok
├── historique-service/             historique (8082)            client Eureka, OpenFeign, Swagger, Lombok
└── gateway-service/                passerelle (8888, Netty)     Gateway WebFlux, client Eureka, Actuator, Swagger WebFlux
    └── src/main/resources/
        ├── application.yml         configuration FINALE : routes dynamiques (E.5)
        ├── application-e2.yml      profil e2 : routes YAML vers adresses fixes (E.2)
        ├── application-e3.yml      profil e3 : routes YAML vers lb:// (E.3)
        └── application-e4.yml      profil e4 : routes Java (bean RouteLocator @Profile("e4")) (E.4)
scenario.py                         rejoue tout le TP et prend les captures (Playwright + Edge)
gen_readme.py                       génère ce README à partir de resultats.json
captures/                           toutes les captures
```

**Choix personnel : un profil Spring par étape de la passerelle.** L'énoncé fait commenter et décommenter des blocs de `application.yml` et l'annotation `@Bean` entre E.2, E.3, E.4 et E.5. J'ai préféré garder chaque configuration dans un fichier de profil (`application-e2.yml`…). La configuration finale demandée (routes dynamiques, routes Java désactivées) est celle du fichier principal. Les étapes précédentes se rejouent sans modifier le code : `java -jar gateway-service.jar --spring.profiles.active=e3`. Le bean `RouteLocator` porte `@Profile("e4")` au lieu d'un `//@Bean` en commentaire, pour le même effet.

## Construire et lancer sans IntelliJ (synthèse Q7)

```bash
cd calculatrice-spring-cloud
mvn clean package -DskipTests          # une seule commande : construit les 4 modules

# dans l'ordre, un terminal par programme :
java -jar eureka-service/target/eureka-service-0.0.1-SNAPSHOT.jar
java -jar calcul-service/target/calcul-service-0.0.1-SNAPSHOT.jar
java -jar calcul-service/target/calcul-service-0.0.1-SNAPSHOT.jar --server.port=8083
java -jar historique-service/target/historique-service-0.0.1-SNAPSHOT.jar
java -jar gateway-service/target/gateway-service-0.0.1-SNAPSHOT.jar      # (--spring.profiles.active=e2|e3|e4)
```

On attend que l'annuaire réponde sur http://localhost:8761 avant de lancer les autres. La passerelle part en dernier pour trouver tous les services dans l'annuaire dès son démarrage.

### Les cinq consoles

{chr(10).join(f"![{c}](captures/consoles/{c})" + chr(10) for c in sorted(p.name for p in (ROOT / "captures" / "consoles").glob("*.png")))}

---

## Partie A : questions de conception

1. **Correspondance nom → adresses.** C'est l'**annuaire Eureka** (`eureka-service`). Chaque instance s'y **inscrit au démarrage** (`registration status: 204`), envoie un battement de cœur toutes les 5 s, et se désinscrit à l'arrêt propre. Si les battements cessent, l'annuaire la retire. Côté appelant, le client Eureka télécharge une **copie locale** de l'annuaire toutes les 5 s (`registry-fetch-interval-seconds`), et LoadBalancer la garde en cache 5 s (`loadbalancer.cache.ttl`). La correspondance vue par `historique-service` est donc rafraîchie en continu, avec quelques secondes de retard au plus.
2. **Point d'entrée unique.** *Avantage* : le client ne connaît qu'une adresse (8888). On peut ajouter, déplacer ou multiplier les microservices sans le modifier, et centraliser les traitements transverses (sécurité, CORS, journalisation, limitation de débit). *Inconvénient* : la passerelle devient un **point de défaillance unique** et un goulot d'étranglement potentiel. Elle ajoute aussi un saut réseau, donc de la latence, à chaque requête. En production, il faut donc la répliquer.
3. **Six requêtes, deux instances.** LoadBalancer fait du tour de rôle : **3 requêtes pour chaque instance**, en alternance. Le client **ne peut pas s'en apercevoir** : la réponse (`5`) et l'URL (`:8888`) sont identiques. Seules les consoles, ou un en-tête ajouté exprès, révèlent l'instance. Vérifié en E.3 (séquence ci-dessous).

## Partie B : l'annuaire

{img(R["dashboard_tous"]["capture"], "Tableau de bord Eureka")}

Le tableau de bord montre le message rouge **THE SELF PRESERVATION MODE IS TURNED OFF**, attendu avec `enable-self-preservation=false`. Dans *General Info*, `registered-replicas` et `unavailable-replicas` sont vides : l'annuaire n'est pas répliqué. La capture ci-dessus est prise une fois tous les services lancés : **CALCUL-SERVICE UP (2)** (8081 et 8083), **HISTORIQUE-SERVICE UP (1)** et **GATEWAY-SERVICE UP (1)**.

**Question B.1.** Chaque programme a son propre processus, sa JVM et son Tomcat embarqué, et surtout **son propre port** (8761, 8081, 8082…). Le système d'exploitation aiguille chaque connexion TCP selon le port de destination. Plusieurs serveurs cohabitent donc sur la même machine sans conflit, comme au TP3.

## Partie C : inscription des microservices

Après l'ajout du client Eureka, aucune ligne de Java n'a été nécessaire pour l'inscription. La console de chaque instance affiche :

```
DiscoveryClient_CALCUL-SERVICE/calcul-service:8081: registering service...
DiscoveryClient_CALCUL-SERVICE/calcul-service:8081 - registration status: 204
Tomcat started on port 8081 (http) with context path '/'
```

**C.1 bis : Lombok.** `Resultat` et `Operation` ne contiennent plus que leurs attributs, avec `@Getter @Setter @NoArgsConstructor @AllArgsConstructor @ToString`. Pour aller plus loin, j'ai aussi remplacé les constructeurs de `CalculController` et `OperationController` par `@RequiredArgsConstructor`.

> ⚠️ **Problème rencontré (Spring Boot 4 / Jackson 3).** Une fois Lombok en place, `POST /operations` avec `{{"operateur":"somme","a":8,"b":2}}` répondait **400**. La console indiquait : `HttpMessageNotReadableException: Cannot map 'null' into type 'int' (set DeserializationFeature.FAIL_ON_NULL_FOR_PRIMITIVES to 'false')`. Spring Boot 4 utilise **Jackson 3**. Celui-ci construit l'objet par le constructeur à tous les arguments généré par `@AllArgsConstructor` (les noms de paramètres sont disponibles grâce à l'option `-parameters` du parent Spring Boot). Les champs absents du JSON (`id`, `resultat`) sont alors passés à `null` pour des `int`/`double`, ce que Jackson 3 refuse par défaut. J'ai gardé les annotations de l'énoncé et ajouté dans `historique-service` la propriété `spring.jackson.deserialization.fail-on-null-for-primitives=false`. Les champs absents valent alors 0, comme avec le constructeur sans argument du TP3.

> ⚠️ **Petit correctif du code fourni.** `List.of(...).contains(null)` lève une `NullPointerException`. Si le corps ne contient pas `operateur`, `calculer` aurait donc répondu 500. J'ai ajouté le test `op.getOperateur() == null ||` avant `contains`.

**C.4 : Swagger UI de l'instance 8081** (`GET /calcul/somme`, a = 2, b = 3) : réponse `{R["c4"]["body"]}`, trace `{", ".join(R["c4"]["trace"])}`.

{img(R["c4"]["capture"])}

**C.5 : seconde instance 8083** (`GET /calcul/produit`, a = 6, b = 7) : réponse `{R["c5"]["body"]}`, trace `{", ".join(R["c5"]["trace"])}`.

{img(R["c5"]["capture"])}

**Question C.1.** Le **nom** (`CALCUL-SERVICE`) sert à **trouver** le service : c'est ce que l'appelant demande (`@FeignClient(name = "CALCUL-SERVICE")`, `lb://CALCUL-SERVICE`). Il regroupe toutes les instances interchangeables. L'**identifiant d'instance** (`calcul-service:8081`, `calcul-service:8083`) distingue **chaque exemplaire**. Il permet à l'annuaire de gérer séparément leurs battements de cœur et leurs désinscriptions, et au répartiteur d'obtenir l'adresse précise (hôte et port) à laquelle envoyer la requête. L'appelant demande donc par nom, et le répartiteur choisit parmi les identifiants.

**Question C.2.** Sans `--server.port=8083`, la seconde instance lirait `server.port=8081` dans `application.properties`. Son Tomcat ne pourrait pas ouvrir le port déjà occupé : le démarrage échouerait avec `Web server failed to start. Port 8081 was already in use` et l'application s'arrêterait. Elle ne s'inscrirait pas (ou se désinscrirait aussitôt) : CALCUL-SERVICE resterait à UP (1).

### C.6 : arrêter puis relancer l'instance 8083

| Action | Tableau de bord | Délai observé |
|---|---|---|
| Arrêt **brutal** de 8083 (`taskkill /F`, pas de désinscription) | CALCUL-SERVICE **UP ({R["c6_arret"]["calcul_up"]})** | {R["c6_arret"]["seconds"]} s |
| Relance de 8083 | CALCUL-SERVICE **UP ({R["c6_relance"]["calcul_up"]})** | {R["c6_relance"]["seconds"]} s (démarrage compris) |

J'ai arrêté le processus **brutalement**, comme un plantage, sans désinscription. L'instance n'a disparu qu'après l'expiration de son bail (10 s sans battement de cœur) et la vérification suivante de l'annuaire (toutes les 5 s). Le délai observé est donc cohérent avec la borne de 15 s annoncée par l'énoncé. Un Ctrl+C l'aurait retirée immédiatement.

{img(R["c6_arret"]["capture"], "Après arrêt de 8083")}

{det("Capture après relance de 8083", [R["c6_relance"]["capture"]])}

## Partie D : OpenFeign

`CalculClient` est maintenant une **interface** `@FeignClient(name = "CALCUL-SERVICE")`. L'adresse `calcul.service.url` a disparu de la configuration.

### D.4 : tests depuis le Swagger UI d'historique-service (http://localhost:8082/swagger-ui.html)

{table(R["d4"], d4_reqs)}

Les requêtes 1, 2 et 3 ont été traitées à tour de rôle par les deux instances : **{seq(R["d4"][:3])}**. Les requêtes 4 (division par 0) et 5 n'en touchent qu'une, ou aucune. L'opérateur `racine` est rejeté par `historique-service` lui-même, sans appel réseau. Les requêtes 6 et 7 n'appellent pas `calcul-service`.

{det("Captures Swagger UI des 7 requêtes de D.4", [r["capture"] for r in R["d4"]])}

**Question D.1. Six envois de la requête 1 :** traces **{seq(R["d1"])}**. La règle : chaque nouvel appel va à l'instance **suivante** de la liste, en boucle. C'est la stratégie **round robin** (tour de rôle), implémentée par `RoundRobinLoadBalancer`, la stratégie par défaut de Spring Cloud LoadBalancer. La classe apparaît dans les journaux de l'expérience D.2.

{det("Capture du 6e envoi", [r["capture"] for r in R["d1"] if r["capture"]])}

**Question D.2. Nom de service erroné (`CALCUL-SERVIC`).** J'ai construit une copie d'`historique-service` avec la faute et l'ai lancée sur le port 8084, sans inscription, pour ne pas perturber le reste. Résultat :

```
{d2.strip()}
```

On obtient **503** avec `{{"erreur":"calcul-service injoignable"}}`. LoadBalancer ne trouve **aucune instance** de `CALCUL-SERVIC` dans l'annuaire (`No servers available for service: CALCUL-SERVIC`). Feign lève alors une `FeignException` (la sous-classe `ServiceUnavailable`, qui n'est pas `BadRequest`). C'est donc le **second bloc `catch (FeignException e)`** qui produit la réponse. Le nom correct a ensuite été remis : le code du dépôt contient `CALCUL-SERVICE`.

## Partie E : la passerelle

### E.2 : routes statiques YAML vers des adresses fixes (profil `e2`)

> ⚠️ **Problème rencontré : `trusted-proxies`.** Au premier essai, la zone *Servers* du Swagger UI de la passerelle affichait `http://localhost:8081`. Chaque *Execute* partait donc directement vers 8081, et le navigateur le bloquait (*Failed to fetch*, CORS). La requête arrivait pourtant à `calcul-service` (trace visible). Cause : depuis le correctif de sécurité **CVE-2025-41235**, Spring Cloud Gateway 5 n'ajoute les en-têtes `X-Forwarded-*` que si l'appelant figure dans `spring.cloud.gateway.server.webflux.trusted-proxies`. Sans ces en-têtes, `server.forward-headers-strategy=framework` n'a rien à exploiter. J'ai ajouté `trusted-proxies: 127\.0\.0\.1|0:0:0:0:0:0:0:1` (uniquement la machine locale) dans `application.yml`. Ensuite, `/docs/calcul` annonce `http://localhost:8888` et l'en-tête `Location` vaut `:8888`.

Swagger UI de la passerelle : liste **Select a definition** et zone **Servers** = `http://localhost:8888` :

{img(R["e2_header_calcul"], "Gateway E.2 calcul")}

{det("Définition historique-service", [R["e2_header_historique"]])}

{table(R["e2"], e2_reqs)}

{det("Captures Swagger UI des requêtes 1 à 6 (E.2)", [r["capture"] for r in R["e2"]])}

**Six clics sur la requête 1 :** traces **{seq(R["e2_repete"])}**. Avec `uri: http://localhost:8081`, la passerelle envoie toujours à la même adresse : l'instance 8083 est ignorée, comme au TP3.

**Question E.1.** Pour transmettre la requête 4, la passerelle ajoute les en-têtes **`X-Forwarded-Host: localhost:8888`**, `X-Forwarded-Port: 8888`, `X-Forwarded-Proto: http` (et `X-Forwarded-Prefix` s'il y a un préfixe). Grâce à `server.forward-headers-strategy=framework`, `historique-service` installe le filtre `ForwardedHeaderFilter`. Celui-ci réécrit la requête vue par l'application avec ces valeurs. `ServletUriComponentsBuilder.fromCurrentRequest()` reconstruit donc l'URL **vue par le client** (`http://localhost:8888/operations`), d'où `Location: {loc(R["e2"][3])}`. Sans ce réglage, on obtiendrait `:8082`, une adresse interne que le client n'est pas censé utiliser.

### E.3 : routes statiques vers l'annuaire, `lb://` (profil `e3`)

**Six clics sur la requête 1 :** traces **{seq(R["e3_repete"])}**. La passerelle résout maintenant `lb://CALCUL-SERVICE` dans l'annuaire et alterne entre les deux instances, comme OpenFeign. Remarque honnête : le 6e clic est retombé sur la même instance que le 5e. Le tour de rôle s'applique à la liste d'instances du cache LoadBalancer, renouvelée toutes les 5 s (`loadbalancer.cache.ttl`) à partir de la copie de l'annuaire. Quand la liste est renouvelée, l'ordre des instances peut changer et une instance peut être servie deux fois de suite. Sur la durée, la répartition reste équilibrée.

{det("Capture du 6e clic (E.3)", [r["capture"] for r in R["e3_repete"] if r["capture"]])}

### E.4 : routes statiques en Java (profil `e4`)

Le bean `RouteLocator` déclare les mêmes quatre routes. Les six requêtes de E.2 donnent les mêmes statuts : **{e4_status}** (E.2 : {e2_status}). La seule différence attendue est l'instance qui répond, puisque les routes Java utilisent `lb://`. Routes en service (`/actuator/gateway/routes`) :

{det("Routes Java vues par l'Actuator + captures E.4", [R["e4_routes"]] + [r["capture"] for r in R["e4"] if r.get("capture")])}

### E.5 : routes dynamiques à partir de l'annuaire (configuration finale)

Zone **Servers** = `http://localhost:8888/calcul-service` : la passerelle retire le préfixe et ajoute `X-Forwarded-Prefix: /calcul-service`.

{img(R["e5_header_calcul"], "Gateway E.5 calcul")}

{det("Définition historique-service (Servers = http://localhost:8888/historique-service)", [R["e5_header_historique"]])}

{table(R["e5"], e5_reqs)}

{det("Captures des requêtes 1 à 6 (E.5)", [r["capture"] for r in R["e5"]])}

> ⚠️ **Problème rencontré : point Actuator `gateway`.** Avec seulement `management.endpoints.web.exposure.include=gateway`, `/actuator/gateway/routes` répondait **404**. Dans Spring Boot 4 / Spring Cloud Gateway 5, l'accès à ce point vaut `none` par défaut (`management.endpoint.gateway.access`). J'ai ajouté `management.endpoint.gateway.access: read-only`, c'est-à-dire en lecture seule. Cela suffit pour lister les routes, sans autoriser leur modification à distance.

**Routes dynamiques** (`http://localhost:8888/actuator/gateway/routes`) : `{", ".join(R["e5_routes"]["ids"])}`

{img(R["e5_routes"]["capture"], "Routes dynamiques")}

**Les routes suivent l'annuaire.** Après l'arrêt d'`historique-service`, sa route a disparu en **{R["e5_sans_historique"]["seconds"]} s** (routes restantes : `{", ".join(R["e5_sans_historique"]["ids"])}`). Après la relance, elle est revenue en **{R["e5_retour_historique"]["seconds"]} s**.

{det("Routes après l'arrêt d'historique-service", [R["e5_sans_historique"]["capture"]])}

**Question E.2.** Pour la même somme : E.3 `GET :8888/calcul/somme?a=2&b=3`, E.5 `GET :8888/calcul-service/calcul/somme?a=2&b=3`.
- *E.3 (routes statiques)* : les URI publiques sont **courtes et indépendantes** du découpage interne. On choisit librement les chemins publics et on peut ajouter des filtres par route (réécriture, sécurité…). En contrepartie, il faut **modifier la passerelle** (une route de plus) à chaque nouveau microservice.
- *E.5 (routes dynamiques)* : **aucune configuration** à écrire. Tout service inscrit dans l'annuaire est accessible automatiquement, et retiré à son arrêt. En contrepartie, l'URI **expose le nom interne** du service, et le client doit changer d'URL si on renomme ou redécoupe les services.

C'est la forme **statique** qui oblige à modifier la passerelle quand on ajoute un microservice.

**Question E.3.** Le *discovery locator* crée une route pour **chaque** service présent dans l'annuaire. Or la passerelle est elle-même cliente Eureka et s'y inscrit sous `GATEWAY-SERVICE`, d'où `/gateway-service/**`. Ce n'est pas gênant pour le fonctionnement : une requête `/gateway-service/actuator/...` est simplement renvoyée vers la passerelle (un saut de plus). C'est en revanche une **exposition** inutile : tout ce que la passerelle publie, comme l'Actuator, devient accessible par cette route. En production, on exclurait ce service avec `spring.cloud.gateway.server.webflux.discovery.locator.include-expression`, ou on protégerait l'Actuator.

---

## Questions de synthèse

**1. Tableau A.3 : où chaque différence a été observée**

| Aspect | Étape |
|---|---|
| Nombre de programmes | B.5, C.5, E.2 (tableau de bord : 3 services, 4 instances) |
| Dépendances Maven + BOM | B.2, C.1, C.7, E.1 |
| Adresse obtenue de l'annuaire | C.7 (`calcul.service.url` supprimé), D.2 |
| Interface `@FeignClient` | D.2, D.4 |
| `FeignException.BadRequest` / `FeignException` | D.3, D.4 (requête 4 : 400), question D.2 (503) |
| Point d'entrée unique 8888 | E.2 |
| Plusieurs instances sollicitées à tour de rôle | D.4, question D.1, E.3 |
| Netty pour la passerelle | E.2 (`Netty started on port 8888`) |
| Arrêt d'une instance : relais par l'autre | C.6, E.5 (route retirée) |
| Un projet, un module par microservice | B.0, C.0, E.1 (`mvn clean package` à la racine) |
| Swagger UI | C.4, D.4, E.2, E.5 |
| Lombok | C.1 bis, C.7 |

**2. Trajet de `POST :8888/historique-service/operations`** avec `{{"operateur":"somme","a":1,"b":2}}` :

```
Client (Swagger UI)
  │ 1. POST http://localhost:8888/historique-service/operations
  ▼
gateway-service (Netty, 8888)
  │ 2. route dynamique ReactiveCompositeDiscoveryClient_HISTORIQUE-SERVICE (Path=/historique-service/**)
  │ 3. filtre RewritePath : /historique-service/operations -> /operations ; + X-Forwarded-Host/Port/Prefix
  │ 4. LoadBalancer : instances de HISTORIQUE-SERVICE dans sa copie de l'annuaire (rafraîchie toutes les 5 s) -> 8082
  │ 5. POST http://<ip>:8082/operations
  ▼
historique-service (Tomcat, 8082)
  │ 6. OperationController.creer -> calculer -> calculClient.calculer("somme", 1, 2)  (proxy OpenFeign)
  │ 7. LoadBalancer : instances de CALCUL-SERVICE dans sa copie de l'annuaire -> tour de rôle : 8081 ou 8083
  │ 8. GET http://<ip>:808x/calcul/somme?a=1&b=2
  ▼
calcul-service (Tomcat, 8081 ou 8083)  trace [calcul-service:808x] somme 1+2
  │ 9. 200 text/plain "3"
  ▼
historique-service : resultat = 3.0, id attribué, Location construit avec X-Forwarded-* (http://localhost:8888/historique-service/operations/N)
  │ 10. 201 Created + JSON
  ▼
gateway-service -> 11. 201 transmis au client
```

En arrière-plan, et pas pendant la requête : chaque programme envoie ses battements de cœur à `eureka-service` (8761) et télécharge la liste des instances toutes les 5 s. Les « consultations de l'annuaire » des étapes 4 et 7 lisent cette **copie locale**, sans appel réseau supplémentaire.

**3. Les trois répartiteurs LoadBalancer.**
- `historique-service` résout **CALCUL-SERVICE**, via OpenFeign.
- `gateway-service` résout **CALCUL-SERVICE** et **HISTORIQUE-SERVICE** (et **GATEWAY-SERVICE** avec les routes dynamiques), via `lb://`.
- `calcul-service` contient aussi LoadBalancer, apporté par le starter client Eureka, mais ne s'en sert pas : il n'appelle personne.

**4. Dépendances par programme**

| Dépendance | calcul-service | historique-service | gateway-service |
|---|---|---|---|
| Client Eureka | **oui** : pour s'inscrire et être trouvé | **oui** : pour s'inscrire et lire l'annuaire (instances de CALCUL-SERVICE) | **oui** : pour `lb://` et les routes dynamiques |
| OpenFeign | non : il n'appelle aucun service | **oui** : appel déclaratif de CALCUL-SERVICE | non : la passerelle transmet, elle n'appelle pas par interface |
| Spring Cloud Gateway | non | non | **oui** : c'est la passerelle (WebFlux, Netty) |

**5. Réponse complète à la question 5 du TP3.** Avec `calcul.service.url=http://localhost:8081`, `historique-service` connaît **une seule** adresse. Les instances supplémentaires ne reçoivent rien. Si 8081 tombe, tout échoue alors que d'autres instances tournent. Et toute nouvelle instance exige de modifier la configuration et de redémarrer. Dans ce TP :
- **Eureka** maintient dynamiquement la liste des instances de chaque service (inscription, battements de cœur, éviction).
- **Spring Cloud LoadBalancer** choisit une instance à chaque appel (round robin).
- **OpenFeign** remplace l'URL par le nom `CALCUL-SERVICE`.
- **Spring Cloud Gateway** applique la même logique côté client avec `lb://` et les routes dynamiques.

On peut maintenant ajouter ou retirer des instances à chaud (C.5, C.6) sans toucher aux autres programmes.

**6. Deux instances d'`historique-service` (8082 et 8084).** Chaque instance a **sa propre** `Map` en mémoire. Trois POST répartis à tour de rôle donnent, par exemple, les ids 1 et 2 sur 8082 et l'id 1 sur 8084 : les **identifiants entrent en collision**. `GET /historique-service/operations` renvoie alors tantôt deux opérations, tantôt une, selon l'instance choisie. Le principe mis en défaut est celui du **service sans état** (*stateless*), condition pour que les instances soient interchangeables. L'état doit sortir de la JVM : base de données partagée par les instances (avec JPA, un `repository` apparaîtrait) ou cache distribué (Redis). Les identifiants seraient alors générés par la base.

**7.** Voir « Construire et lancer sans IntelliJ » plus haut : `mvn clean package` à la racine, puis cinq `java -jar` dans l'ordre eureka → calcul (×2) → historique → gateway.

**8. `@GetMapping("/calcul/{{operateur}}")` des deux côtés.** Dans `CalculController`, l'annotation décrit une requête **reçue** : Spring MVC aiguille vers cette méthode les GET entrants qui correspondent. C'est le **serveur**. Dans l'interface `CalculClient`, elle décrit une requête **envoyée** : OpenFeign génère une implémentation qui **construit** cette requête (chemin, paramètres) et l'émet vers une instance choisie par LoadBalancer. C'est le **client**. Les mêmes annotations servent donc de **contrat** lu dans les deux sens.

**9. Un projet IntelliJ, des modules indépendants ?** Non, l'indépendance n'est pas remise en cause :
- **JVM** : une JVM par programme (5 processus `java`, voir les consoles).
- **Port** : un port par instance (8761, 8081, 8083, 8082, 8888).
- **.jar** : un `.jar` exécutable par module, dans son propre `target/`, avec son propre `pom.xml` et son parent Spring Boot. Le pom racine ne fait qu'agréger les modules.
- **Cycle de vie** : chaque programme se lance, s'arrête et se redéploie seul. Je l'ai fait en C.6 (8083), en E.5 (historique) et à chaque changement de profil de la passerelle, sans toucher aux autres.

Le regroupement ne concerne que le **code source** et la **construction**.

**10. Adresse de la zone Servers.** springdoc la calcule à partir de la **requête reçue** quand il génère `/v3/api-docs`. Avec `server.forward-headers-strategy=framework`, cette requête est réécrite à partir des en-têtes `X-Forwarded-Host/Port/Proto` ajoutés par la passerelle, plus `X-Forwarded-Prefix: /calcul-service` en E.5. D'où `http://localhost:8888` en E.2 et `http://localhost:8888/calcul-service` en E.5. Sans ce réglage, la zone Servers afficherait l'adresse interne de l'instance qui a servi la description (par exemple `http://169.254.x.x:8081`). Chaque *Execute* contournerait alors la passerelle : il échouerait si cette adresse n'est pas joignable depuis le navigateur, et ne bénéficierait ni du point d'entrée unique ni de la répartition de charge. En E.5, il manquerait en plus le préfixe. C'est exactement ce que j'ai observé tant que `trusted-proxies` n'était pas configuré (voir E.2) : le réglage côté microservice ne suffit pas, il faut aussi que la passerelle envoie les en-têtes.

**11. Lombok.** Les méthodes générées n'existent pas dans les `.java`. Lombok, exécuté comme **processeur d'annotations** par `javac` (`annotationProcessorPaths`), les ajoute à l'arbre syntaxique pendant la compilation. Elles se trouvent donc dans le **bytecode** : `target/classes/com/exemple/historique/model/Operation.class` contient `getId()`, `setOperateur(...)`, les deux constructeurs et `toString()`. Lombok n'est plus nécessaire à l'exécution, puisque le `.class` est déjà complet. On peut donc l'exclure du `.jar` (`<optional>true</optional>`, `<excludes>` du `spring-boot-maven-plugin`).
"""
(ROOT / "README.md").write_text(md, encoding="utf-8")
print("README ok", len(md))
