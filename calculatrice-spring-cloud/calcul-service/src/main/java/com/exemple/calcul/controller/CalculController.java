package com.exemple.calcul.controller;

import com.exemple.calcul.model.Resultat;
import com.exemple.calcul.service.Calculatrice;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/** Ressource /calcul. Le constructeur (attribut final) est genere par Lombok. */
@RestController
@RequestMapping("/calcul")
@RequiredArgsConstructor
public class CalculController {

    private static final String ERREUR_DIVISION = "Erreur : division par 0 impossible";

    private final Calculatrice calculService;

    // Port de cette instance, lu dans la configuration (C.3)
    @Value("${server.port}")
    private int port;

    @GetMapping(value = "/somme", produces = MediaType.TEXT_PLAIN_VALUE)
    public ResponseEntity<String> somme(@RequestParam("a") int a, @RequestParam("b") int b) {
        System.out.println("[calcul-service:" + port + "] somme " + a + "+" + b);
        return ResponseEntity.ok(String.valueOf(calculService.somme(a, b)));
    }

    @GetMapping(value = "/soustraction", produces = MediaType.TEXT_PLAIN_VALUE)
    public ResponseEntity<String> soustraction(@RequestParam("a") int a, @RequestParam("b") int b) {
        System.out.println("[calcul-service:" + port + "] soustraction " + a + "-" + b);
        return ResponseEntity.ok(String.valueOf(calculService.soustraction(a, b)));
    }

    @GetMapping(value = "/produit", produces = MediaType.TEXT_PLAIN_VALUE)
    public ResponseEntity<String> produit(@RequestParam("a") int a, @RequestParam("b") int b) {
        System.out.println("[calcul-service:" + port + "] produit " + a + "*" + b);
        return ResponseEntity.ok(String.valueOf(calculService.produit(a, b)));
    }

    @GetMapping(value = "/division", produces = MediaType.TEXT_PLAIN_VALUE)
    public ResponseEntity<String> division(@RequestParam("a") int a, @RequestParam("b") int b) {
        System.out.println("[calcul-service:" + port + "] division " + a + "/" + b);
        if (b == 0) {
            return ResponseEntity.badRequest().body(ERREUR_DIVISION);
        }
        return ResponseEntity.ok(String.valueOf(calculService.division(a, b)));
    }

    @GetMapping(value = "/produit/{a}/{b}", produces = MediaType.TEXT_PLAIN_VALUE)
    public ResponseEntity<String> produitChemin(@PathVariable("a") int a, @PathVariable("b") int b) {
        System.out.println("[calcul-service:" + port + "] produit (chemin) " + a + "*" + b);
        return ResponseEntity.ok(String.valueOf(calculService.produit(a, b)));
    }

    @GetMapping("/somme/detail")
    public Resultat sommeDetail(@RequestParam("a") int a, @RequestParam("b") int b) {
        return new Resultat("somme", a, b, calculService.somme(a, b));
    }

    @GetMapping("/division/detail")
    public ResponseEntity<Resultat> divisionDetail(@RequestParam("a") int a, @RequestParam("b") int b) {
        if (b == 0) {
            return ResponseEntity.badRequest().build();
        }
        return ResponseEntity.ok(new Resultat("division", a, b, calculService.division(a, b)));
    }
}
