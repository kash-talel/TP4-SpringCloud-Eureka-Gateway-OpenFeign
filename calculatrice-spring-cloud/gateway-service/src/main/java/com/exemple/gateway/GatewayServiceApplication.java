package com.exemple.gateway;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.cloud.gateway.route.RouteLocator;
import org.springframework.cloud.gateway.route.builder.RouteLocatorBuilder;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Profile;

@SpringBootApplication
public class GatewayServiceApplication {

    public static void main(String[] args) {
        SpringApplication.run(GatewayServiceApplication.class, args);
    }

    // Etape E.4 : equivalent Java des routes de application.yml.
    // A l'etape E.5, l'enonce demande de commenter @Bean ; ici le bean n'est cree
    // qu'avec le profil "e4" (--spring.profiles.active=e4), ce qui revient au meme
    // sans modifier le code pour rejouer l'etape.
    @Bean
    @Profile("e4")
    RouteLocator routes(RouteLocatorBuilder builder) {
        return builder.routes()
                .route("route-calcul",
                        r -> r.path("/calcul/**")
                              .uri("lb://CALCUL-SERVICE"))
                .route("route-historique",
                        r -> r.path("/operations/**")
                              .uri("lb://HISTORIQUE-SERVICE"))
                // Routes de Swagger UI (equivalent de doc-calcul et doc-historique)
                .route("doc-calcul",
                        r -> r.path("/docs/calcul")
                              .filters(f -> f.setPath("/v3/api-docs"))
                              .uri("lb://CALCUL-SERVICE"))
                .route("doc-historique",
                        r -> r.path("/docs/historique")
                              .filters(f -> f.setPath("/v3/api-docs"))
                              .uri("lb://HISTORIQUE-SERVICE"))
                .build();
    }
}
