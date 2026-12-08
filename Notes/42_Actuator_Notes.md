# Spring Boot – Actuator (Spring Boot #42)

<!-- nav -->
⬅ [41 Spring Boot – Security, Part 9: Role Based Authorization with Annotations (Method Security)](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/41_Security_Part9_Method_Security_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [43 Spring Boot – @ConfigurationProperties](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/43_ConfigurationProperties_Notes.md) ➡
<!-- nav -->

Source: https://drive.google.com/file/d/1cwQnr2E24hQlt9x-3yo5QiNb9wmk3Ldy/view?usp=drive_link (sample API keys are left out of these notes). Everything below was run on Spring Boot 3.5 (the responses quoted are from that run).

**Actuator provides production ready endpoints to monitor and manage the Spring Boot application.**

![Actuator overview](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/42_Actuator_Notes-01.png)

## 1. Project setup

`pom.xml`:

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-actuator</artifactId>
</dependency>
```

`application.properties`:

```properties
spring.application.name=order-service

# by default the path is /actuator
management.endpoints.web.base-path=/manage

# Expose all actuator endpoints. By default only '/actuator/health' and '/actuator/info' are exposed.
# '*' exposes all the endpoints.
# Use comma separated values like: health,info,metrics,loggers etc. to expose selected endpoints.
management.endpoints.web.exposure.include=*
```

(Verified: with `base-path=/manage`, `/manage/health` works and `/actuator/health` gives `404`.) Start the server and hit the Actuator endpoints: **Health API** `/manage/health`, **Metrics API** `/manage/metrics` (it gives the list of all metric names available; then hit a specific one like `/manage/metrics/jvm.memory.used`).

Exposed vs enabled: an endpoint has to be **enabled/accessible** and **exposed** (over web). Exposing everything (`*`) is fine for learning, but in production expose only what you need and secure it (section 6).

## 2. Some useful built in endpoints

### 2.1 `GET /health`

Provides the **health status** of our application: **`UP`, `DOWN`, `OUT_OF_SERVICE`, `UNKNOWN`.** The overall status is the worst of all components; when it is `DOWN` the HTTP status is **503** (verified), which load balancers and Kubernetes probes use.

The health endpoint can be **extended** to add additional checks like **DB health, cache status** and so on, beyond just the application's own status, by implementing `HealthIndicator`:

**Adding a DB health check:**

```java
@Component
public class DatabaseHealthIndicator implements HealthIndicator {

    @Override
    public Health health() {
        boolean isDBUp = checkDBConnection();
        return isDBUp ? Health.up().withDetail("DB", "Available").build()
                      : Health.down().withDetail("DB", "Not-Available").build();
    }

    private boolean checkDBConnection() {
        // check whether the DB is up or not
        return true;
    }
}
```

**Adding a cache health check:**

```java
@Component
public class CacheHealthIndicator implements HealthIndicator {

    @Override
    public Health health() {
        boolean isCacheUp = checkCacheStatus();
        return isCacheUp ? Health.up().withDetail("Cache", "Available").build()
                         : Health.down().withDetail("Cache", "Not-Available").build();
    }

    private boolean checkCacheStatus() {
        // check the cache status
        return false;
    }
}
```

The component name in the output is the class name without `HealthIndicator`, lower-cased (`database`, `cache`; verified `"cache":{"status":"DOWN"...}`). Spring Boot also registers indicators for the DB, disk space, Redis, Kafka and so on, when those are on the classpath.

By default **it shows only the overall status** of the application. For more details add:

```properties
# to view the details in the health endpoint
management.endpoint.health.show-details=always
```

Then the response lists every component:

```json
{
  "status": "DOWN",
  "components": {
    "cache":     { "status": "DOWN", "details": { "Cache": "Not-Available" } },
    "diskSpace": { "status": "UP",   "details": { "total": 250685575168, "free": 53478277120, "threshold": 10485760 } },
    "ping":      { "status": "UP" }
  }
}
```

### 2.2 `GET /metrics` and `GET /metrics/{metric name}`

There are so many metrics; some important ones:

| Group | Metric name | What it represents | Example |
|---|---|---|---|
| **JVM memory** | `jvm.memory.used` | memory currently in use by the JVM | `{"statistic":"VALUE","value":99478616}` |
| | `jvm.memory.max` | max memory the JVM can use | `{"statistic":"VALUE","value":10989076477}` |
| **Garbage collection** | `jvm.gc.pause` | time spent in GC. `COUNT`: total number of GC events; `TOTAL_TIME`: total time spent in GC (seconds); `MAX`: longest single GC pause observed | `COUNT 12`, `TOTAL_TIME 2.305`, `MAX 0.9` |
| **Threads** | `jvm.threads.live` | number of live threads | `22` |
| | `jvm.threads.peak` | peak live thread count since the JVM started | |
| **System** | `system.cpu.usage` | CPU used by the system / JVM, range 0.0 to 1.0 (`0.10` means 10%) | |
| **HTTP server / requests** | `http.server.requests` | `COUNT`: total number of HTTP requests received; `TOTAL_TIME`: total time spent handling all requests (seconds); `MAX`: longest time taken to handle a single request | `COUNT 152`, `TOTAL_TIME 23.45`, `MAX 0.89`, with `availableTags` `method` (GET, POST) and `status` (200, 404, 500) |
| **Database / JDBC** | `jdbc.connections.active` | connections currently in use | `3` |
| | `jdbc.connections.idle` | idle connections in the pool | `7` |
| | `jdbc.connections.max` | max connections allowed | `10` |

A specific metric can be filtered by its tags: `/metrics/http.server.requests?tag=status:500`.

### 2.3 `GET /threaddump`

Helps to **diagnose deadlocks or thread leaks:** which threads are active, blocked or waiting, the **stack trace for each thread** (what code it is executing), the thread name, id, priority and so on:

```json
[
  {
    "threadName": "main", "threadId": 1,
    "blockedTime": -1, "blockedCount": 0, "waitedTime": -1, "waitedCount": 0,
    "threadState": "RUNNABLE",
    "stackTrace": [ "com.concepts.MyService.methodName(MyService.java:142)",
                    "com.concepts.ActuatorApp.main(ActuatorApp.java:10)" ]
  },
  {
    "threadName": "thread2", "threadId": 2,
    "threadState": "WAITING",
    "stackTrace": [ "com.concepts.ClassName.methodName(ClassName.java:12)" ]
  }
]
```

### 2.4 Other endpoints available

See the official documentation ("Endpoints :: Spring Boot").

| Endpoint | Method | What it does |
|---|---|---|
| `/heapdump` | GET | downloads the JVM heap as an `.hprof` file |
| `/mappings` | GET | lists all Spring MVC request mappings |
| `/beans` | GET | displays a complete list of all the Spring beans in your application |
| `/configprops` | GET | lists all `@ConfigurationProperties` beans |
| `/loggers` | GET (and POST to change) | lists all loggers and their current levels; a `POST` changes a level at run time |
| `/shutdown` | POST | lets the application be gracefully shut down |
| `/env` | GET | shows environment properties |
| `/env/{property}` | GET | shows a specific environment property |
| `/health`, `/info`, `/metrics`, `/threaddump` | GET | as above |

(`/env` masks the values by default: verified `"value":"******"`; `/info` is empty until you add `info.*` properties or contributors.)

## 3. Restricted by default: `/shutdown` and `/heapdump`

By default the access to all endpoints except **`/shutdown`** and **`/heapdump`** is unrestricted. **Both are very critical:**

- `/shutdown` can **stop your application,**
- `/heapdump` can **expose sensitive information** about your application, like tokens and passwords (they sit in memory).

So by default they are **restricted,** and Spring Boot specifically wants us to unrestrict them (assuming we have accepted the risk involved). Verified: with all endpoints exposed, both returned `404` until enabled.

```properties
# by default the path is /actuator
management.endpoints.web.base-path=/manage

# Expose all actuator endpoints ... 
management.endpoints.web.exposure.include=*

# to view the details in the health endpoint
management.endpoint.health.show-details=always

# make the heap dump available (the access setting; Spring Boot 3.4 and later)
management.endpoint.heapdump.access=unrestricted
```

(In Spring Boot 3.3 and earlier the switches were `management.endpoint.shutdown.enabled=true` and so on; from 3.4 the property is `management.endpoint.<id>.access=none|read-only|unrestricted`, as above. Heap dumps and shutdown should stay off in production unless protected.)

## 4. Securing the Actuator endpoints

We have covered Spring Security in depth ([33](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/33_Security_Part1_Setup_and_Architecture_Notes.md) to [41](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/41_Security_Part9_Method_Security_Notes.md)). The Actuator is just another set of URLs, so the security configuration applies:

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-security</artifactId>
</dependency>
```

```java
@Configuration
@EnableWebSecurity
public class SecurityConfig {

    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {

        http.authorizeHttpRequests(auth -> auth
                .requestMatchers("/manage/health", "/manage/info").permitAll()   // public
                .anyRequest().authenticated()                                    // everything else requires login
            )
            .httpBasic(Customizer.withDefaults());                               // basic auth for simplicity

        return http.build();
    }
}
```

```properties
spring.security.user.name=user
spring.security.user.password=pass
spring.security.user.roles=ADMIN
```

Trying to access `/manage/env` **without** authentication: the request is **denied.** After a **successful authentication** (Basic auth) we are able to access it. (Stronger: restrict by role, for example `.requestMatchers("/manage/**").hasRole("ADMIN")`, or use `EndpointRequest.toAnyEndpoint()`.)

## 5. Custom Actuator endpoint

A class annotated with `@Endpoint(id = "custom endpoint name")`. The **`id` forms the URL path:** `/actuator/{id}` (here `/manage/{id}`).

```java
@Component
@Endpoint(id = "my-custom-stats")
public class MyCustomStatsEndpoint { ... }       // our endpoint becomes '/manage/my-custom-stats'
```

Types of operations our custom endpoint can support:

| Annotation | HTTP equivalent |
|---|---|
| `@ReadOperation` | **GET** |
| `@WriteOperation` | **POST** |
| `@DeleteOperation` | **DELETE** |

```java
@Component
@Endpoint(id = "my-custom-stats")
public class MyCustomStatsEndpoint {

    @ReadOperation
    /* the return type can be any serializable object like Map, List, String, POJO, primitive etc. */
    public String readAll() {
        return "Hello, Spring Boot!";
    }

    @ReadOperation
    /*
      /my-custom-stats/{name}/{message}
      the selectors follow the sequence of the method parameters
    */
    public String read(@Selector String name, @Selector String message) {
        return "Hello : " + name + " msg for you is: " + message;
    }

    @WriteOperation
    public String refresh() {
        // simulate, say, a cache refresh
        return "refreshed";
    }

    @DeleteOperation
    public String remove(@Selector String key) {
        return "reset done for key : " + key;
    }
}
```

Expose it (include its id) in `application.properties`:

```properties
management.endpoints.web.base-path=/manage
management.endpoints.web.exposure.include=my-custom-stats,health,info
```

Verified calls:

| Call | Response |
|---|---|
| `GET /manage/my-custom-stats` | `Hello, Spring Boot!` |
| `GET /manage/my-custom-stats/bob/hello` | `Hello : bob msg for you is: hello` |
| `POST /manage/my-custom-stats` | `refreshed` |
| `DELETE /manage/my-custom-stats/key1` | `reset done for key : key1` |

For **POST and DELETE operations authentication is required** when security is on; with CSRF enabled you also need the CSRF token, so the stateless Basic setup of [36](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/36_Security_Part4_Basic_Authentication_Notes.md) disables it:

```java
http.authorizeHttpRequests(auth -> auth.anyRequest().authenticated())
    .csrf(csrf -> csrf.disable())
    .httpBasic(Customizer.withDefaults());
```

## 6. Pushing the metrics to a monitoring platform (Datadog, Prometheus, CloudWatch)

All the metrics of Actuator are built on **Micrometer.** Adding the registry for a monitoring platform makes Spring Boot **push (or expose) all the metrics automatically.** Example with **Datadog** (we can push to others the same way: Prometheus, CloudWatch, ...):

`pom.xml`:

```xml
<dependency>
    <groupId>io.micrometer</groupId>
    <artifactId>micrometer-registry-datadog</artifactId>
</dependency>
```

`application.properties`:

```properties
management.datadog.metrics.export.apiKey=<your-datadog-api-key>
# only when this is true it tries to push the metrics
management.datadog.metrics.export.enabled=true
# every 5s it will push the metrics to Datadog
management.datadog.metrics.export.step=5s
```

All the metrics of Spring Boot Actuator are automatically pushed to Datadog. (Never commit the API key: use an environment variable. For **Prometheus** add `micrometer-registry-prometheus` and expose `/actuator/prometheus`, which Prometheus **scrapes** instead of being pushed to.)

## 7. Summary

| Need | Use |
|---|---|
| is the app alive (probes) | `/health` (plus `HealthIndicator`s, `show-details`) |
| numbers over time | `/metrics`, Micrometer registry to Datadog / Prometheus |
| debug a hang | `/threaddump`, `/heapdump` (protected) |
| what is configured | `/env`, `/configprops`, `/beans`, `/mappings` |
| change log level live | `/loggers` |
| your own operational endpoint | `@Endpoint` + `@ReadOperation` / `@WriteOperation` / `@DeleteOperation` |
| keep it safe | expose only what you need, put it behind Spring Security, keep `/shutdown` and `/heapdump` off |

**In simple words:** Actuator is the dashboard of your running application: is it healthy, how much memory and CPU it uses, which threads are stuck. You choose which gauges are visible, lock the dangerous ones, and can add your own.

---

<!-- nav -->
⬅ [41 Spring Boot – Security, Part 9: Role Based Authorization with Annotations (Method Security)](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/41_Security_Part9_Method_Security_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [43 Spring Boot – @ConfigurationProperties](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/43_ConfigurationProperties_Notes.md) ➡
<!-- nav -->
