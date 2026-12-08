# Spring Boot – Security, Part 3: Form Based Authentication and Role Based Access (Spring Boot #35)

<!-- nav -->
⬅ [34 Spring Boot – Security, Part 2: User Creation and Password Encoding](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/34_Security_Part2_User_Creation_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [36 Spring Boot – Security, Part 4: Basic Authentication](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/36_Security_Part4_Basic_Authentication_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1HKMoc-gPt8Sv05ePDcJmRg_XXA2_h1Ua/view?usp=drive_link (the same single Drive file as [34 User Creation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/34_Security_Part2_User_Creation_Notes.md), titled "Security Part 2 and Part 3"; this note covers its form login half), plus the handwritten Security notes https://drive.google.com/file/d/141vCj7skqYhz12hdTGAyYns6Kw1CFCvG/view?usp=drive_link (covering Security Parts 1 to 9). Everything below was verified on a real server with Spring Boot 3.5.

## 1. Form login authentication

It is a **stateful** authentication method. **Stateful** means the server **maintains the user's authentication state (the session)** so the user does not have to provide username and password with every request.

- The user enters credentials (username and password) in an **HTML login form.**
- On successful authentication a **session (`JSESSIONID`) is created** to maintain the authentication state across requests.
- With subsequent requests the client passes **only the `JSESSIONID`,** not username and password. The server validates it against the stored session.
- It is the **default authentication method** of Spring Boot Security.
- Default login URL: **`/login`.** Default logout URL: **`/logout`.**

### Session timeout and storing sessions in a DB

By default the **time to live of the HTTP session is 30 minutes** (depends on the servlet container). We can configure it:

```properties
server.servlet.session.timeout=1m
```

Now after 1 minute of **inactivity** the session expires. (If the user keeps sending requests, the session keeps being extended and does not expire.)

We can also **store the session in the DB.** Add the dependency:

```xml
<dependency>
    <groupId>org.springframework.session</groupId>
    <artifactId>spring-session-jdbc</artifactId>
</dependency>
```

and in `application.properties`:

```properties
spring.session.store-type=jdbc
spring.session.jdbc.initialize-schema=always
server.servlet.session.timeout=5m
```

(In Spring Boot 3.x the `spring.session.store-type` property was removed; the JDBC store is picked automatically when `spring-session-jdbc` is on the classpath, and `spring.session.jdbc.initialize-schema=always` is still valid.)

Spring Boot **automatically creates and manages the `SPRING_SESSION` table** for us (and `SPRING_SESSION_ATTRIBUTES`). The row holds `PRIMARY_ID`, `SESSION_ID`, `CREATION_TIME`, `LAST_ACCESS_TIME`, `MAX_INACTIVE_INTERVAL`, `EXPIRY_TIME` and `PRINCIPAL_NAME`. The **expiry time keeps increasing if the user keeps sending requests.**

## 2. Flow of form based authentication

### 2.1 The user logs in for the first time

No session exists at this point, only the user exists. The `/login` API is invoked (the browser posts the form with `username`, `password` and the `_csrf` hidden field).

![Form login flow](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/35_Security_Part3_Form_Based_Authentication_Notes-01.png)

Within the **Security Filter Chain** the flow is (numbering follows the architecture in [33](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/33_Security_Part1_Setup_and_Architecture_Notes.md)):

1. **`UsernamePasswordAuthenticationFilter`** reads the form and creates an **unauthenticated `UsernamePasswordAuthenticationToken`** (`authenticated = false`).
2. It passes it to the **`AuthenticationManager`** (`ProviderManager`), which finds that `DaoAuthenticationProvider` supports this token type and **delegates** to it.
3. `DaoAuthenticationProvider` fetches the user from the **`UserDetailsService`** (in memory or DB).
4. It **validates the incoming username and password** with the **`PasswordEncoder`** (hashed incoming password against the stored hashed one).
5. On success it returns a **fully authenticated token** (`authenticated = true`, with the roles).
6. The filter **stores it in the `SecurityContext`.**
7. The **`HttpSessionSecurityContextRepository`** **creates a new HTTP session** and **saves the `SecurityContext` inside it;** the response carries the **`JSESSIONID` cookie.**

After successful authentication:

- If the **`/login`** endpoint was used directly, it redirects to the **default endpoint** (`/`).
- If **any specific endpoint** was requested earlier (for example `/users`), then after successful authentication **that specific endpoint** is invoked (the saved request, `/users?continue`).

(Verified: an anonymous `GET /users` gave `302` to `/login`; a correct `POST /login` gave `302` to `/` and a `JSESSIONID` cookie; a wrong password gave `302` to `/login?error`.)

### 2.2 After authentication, the user invokes any subsequent API

Within the Security Filter Chain:

1. The browser sends the request with the **`JSESSIONID`** cookie.
2. The security context repository finds the session and **restores the `SecurityContext`** (the authenticated user) for this request. **No username and password check happens again.**
3. The request continues to the `AuthorizationFilter` and then to the controller.

(Verified: `GET /users` with the cookie returned `200`.)

If we just look at it, **we did not write a single line of code,** it is all handled by the framework, because it is the **default** authentication method. The default configuration of Spring Boot (`SpringBootWebSecurityConfiguration`):

```java
@Bean
@Order(SecurityProperties.BASIC_AUTH_ORDER)
SecurityFilterChain defaultSecurityFilterChain(HttpSecurity http) throws Exception {
    http.authorizeHttpRequests((requests) -> requests.anyRequest().authenticated());
    http.formLogin(withDefaults());
    http.httpBasic(withDefaults());
    return http.build();
}
```

All we added is the dependencies and configuration:

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-security</artifactId>
</dependency>
<dependency>
    <groupId>org.springframework.session</groupId>
    <artifactId>spring-session-jdbc</artifactId>
</dependency>
```

```properties
spring.security.user.name=user
spring.security.user.password=pass
spring.session.jdbc.initialize-schema=always
server.servlet.session.timeout=5m
```

## 3. Customising the security filter chain

If we want to change things like the default login and logout page or relax authentication for a few endpoints, we **override the default `SecurityFilterChain`** with our own bean:

```java
@Configuration
@EnableWebSecurity
public class SecurityConfig {

    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {

        http
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/users").permitAll()
                .anyRequest().authenticated()
            )
            .formLogin(Customizer.withDefaults());

        return http.build();
    }
}
```

(Rules are checked **in order, first match wins:** put the specific matchers before `anyRequest()`.)

## 4. Authorization: the `AuthorizationFilter`

Form based authentication is clear, but one thing is left: the **`AuthorizationFilter`.** Once the user is authenticated and tries to access a resource, an **authorization check is mandatory** to make sure the user **has the permission** to access it. **By default Spring Boot Security does not put any restriction on any resource** (any authenticated user may access it); **we have to do it manually.**

```java
@Configuration
@EnableWebSecurity
public class SecurityConfig {

    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {

        http
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/users").hasRole("USER")
                .anyRequest().authenticated()
            )
            .formLogin(Customizer.withDefaults());

        return http.build();
    }
}
```

```properties
# creating username and password and assigning the ROLE to the user
spring.security.user.name=user
spring.security.user.password=pass
spring.security.user.roles=USER

# just for storing the session details in DB
spring.session.jdbc.initialize-schema=always
server.servlet.session.timeout=5m
```

Now any user trying to access `/users` must have the **`ROLE_USER`** role. While using `hasRole` we **do not need to add `ROLE_`,** it gets appended automatically.

The `AuthorizationFilter` validates whether the endpoint has any restriction (the user must have a specific role); if yes, it **matches the role present in the `SecurityContext` with what is required.** If the required role is missing it throws a **FORBIDDEN (403)** exception. (Verified: a logged in user with only `ROLE_ADMIN` got `403` on `/users`, which needs `USER`.)

Generally we can give **any name** to a role (`ADMIN`, `USER`, `ANONYMOUS`, ...) as it is just a string, but follow a proper meaning. **More than 1 role** can be assigned to a user:

```java
.requestMatchers("/users").hasAnyRole("USER", "ADMIN")
```

```properties
spring.security.user.roles=USER, ADMIN
```

| Check | Meaning |
|---|---|
| `hasRole("USER")` | needs authority `ROLE_USER` |
| `hasAnyRole("USER", "ADMIN")` | any of them |
| `hasAuthority("ORDER_READ")` / `hasAnyAuthority(...)` | exact authority string, no prefix added |
| `permitAll()` | no authentication needed |
| `authenticated()` | any logged in user |
| `denyAll()` | nobody |

## 5. Controlling sessions per user

One user can keep logging in from different browsers. To **limit the sessions per user:**

```java
@Bean
public SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {

    http
        .authorizeHttpRequests(auth -> auth
            .requestMatchers("/users").hasRole("USER")
            .anyRequest().authenticated()
        )
        .sessionManagement(session -> session
            .maximumSessions(1)
            .maxSessionsPreventsLogin(true)
        )
        .formLogin(Customizer.withDefaults());

    return http.build();
}
```

With `maximumSessions(1)` and `maxSessionsPreventsLogin(true)`, a **second login while the first session is active is rejected** (verified: `302` to `/login?error`). With `false` (the default) the **older session is expired** instead.

## 6. Session creation policies

```java
.sessionManagement(session -> session
    .sessionCreationPolicy(SessionCreationPolicy.IF_REQUIRED)
)
```

| Policy | Behaviour |
|---|---|
| **`IF_REQUIRED`** | an `HttpSession` is created **only when needed** (**default**). For example, for a public API which needs no authentication, no `HttpSession` is created |
| **`ALWAYS`** | an `HttpSession` is **always** created; if one is already present, it is used. Even for a public API the session is created |
| **`NEVER`** | Spring Security **does not create** a session, but uses one if it is already present |
| **`STATELESS`** | **no session is created** (and none is used). For stateless applications (Basic, JWT) |

## 7. Disadvantages of form based authentication

1. **Vulnerable to security issues like CSRF and session hijacking.** By default CSRF is enabled for form based login and **we should not disable it:**

```java
http
    .authorizeHttpRequests(auth -> auth.anyRequest().authenticated())
    .csrf(csrf -> csrf.disable())      // we should not do this for form based authentication
    .formLogin(Customizer.withDefaults());
```

2. **Session management is a big overhead,** and in a **distributed system** it can lead to **scalability issues.**
3. **Database load:** with multiple servers we might need to store the session in a DB or cache, which again needs memory and lookup time and can cause latency.

These problems are why stateless methods like Basic and JWT exist ([36](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/36_Security_Part4_Basic_Authentication_Notes.md), [37](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/37_Security_Part5_JWT_Basics_Notes.md)).

**In simple words:** form login is like a wristband at a festival: show your ID once at the gate (login) and the server gives you a wristband (`JSESSIONID`) that every stall checks. Easy for you, but the festival has to remember every wristband it has handed out.

---

<!-- nav -->
⬅ [34 Spring Boot – Security, Part 2: User Creation and Password Encoding](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/34_Security_Part2_User_Creation_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [36 Spring Boot – Security, Part 4: Basic Authentication](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/36_Security_Part4_Basic_Authentication_Notes.md) ➡
<!-- nav -->
