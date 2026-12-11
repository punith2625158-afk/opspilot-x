FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /app
COPY pom.xml .
COPY src src
# Keep downloaded artifacts across retries within a BuildKit builder.
RUN --mount=type=cache,target=/root/.m2,sharing=locked set -eu; \
    for attempt in 1 2 3; do \
      if mvn -B -U package -DskipTests > /tmp/maven-build.log 2>&1; then \
        cat /tmp/maven-build.log; exit 0; \
      fi; \
      cat /tmp/maven-build.log; \
      if [ "$attempt" = 3 ] || ! grep -Eq 'status code: 429|Too Many Requests' /tmp/maven-build.log; then exit 1; fi; \
      sleep "$((attempt * 15))"; \
    done
FROM eclipse-temurin:21-jre
WORKDIR /app
COPY --from=build /app/target/gateway-0.1.0.jar app.jar
USER 10001
EXPOSE 8080
ENTRYPOINT ["java","-jar","app.jar"]
