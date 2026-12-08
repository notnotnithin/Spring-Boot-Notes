# Spring Boot – Security, Part 4: Basic Authentication (Spring Boot #36)

<!-- nav -->
⬅ [35 Spring Boot – Security, Part 3: Form Based Authentication and Role Based Access](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/35_Security_Part3_Form_Based_Authentication_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [37 Spring Boot – Security, Part 5: JWT Basics](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/37_Security_Part5_JWT_Basics_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/17oyaGwIItZpsRyQsDjXwHr1WUuFcVUAe/view?usp=drive_link (typed notes), handwritten Security notes https://drive.google.com/file/d/141vCj7skqYhz12hdTGAyYns6Kw1CFCvG/view?usp=drive_link (covering Security Parts 1 to 9). The responses below were verified by running Spring Boot 3.5.

## 1. What is Basic Authentication

It is a **stateless** authentication method. **Stateless** means the server **does not maintain the user authentication state (no session).** The client has to pass the username and password **with every request** in the `Authorization` header:

```
Authorization: Basic <base64(username:password)>
```

The credentials are encoded with **Base64 (not encrypted),** which makes it **insecure over plain HTTP** (anyone who sees the header can decode it in one line). Always use HTTPS.

Example for `alice:pw1`: `Authorization: Basic YWxpY2U6cHcx`.

## 2. Step by step

**1st: create a user.** All possible ways to create users (and to create them dynamically, the industry standard way, in a DB or in memory) are in [34 User Creation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/34_Security_Part2_User_Creation_Notes.md). For testing:

```properties
# creating username and password and assigning the ROLE to the user
spring.security.user.name=user
spring.security.user.password=pass
spring.security.user.roles=ADMIN
```

**2nd: the filter that reads the header.** `BasicAuthenticationFilter` (through `BasicAuthenticationConverter`) does this:

```java
@Override
public UsernamePasswordAuthenticationToken convert(HttpServletRequest request) {
    /* Reads the Authorization header */
    String header = request.getHeader(HttpHeaders.AUTHORIZATION);

    if (header == null) {
        return null;
    }

    header = header.trim();

    if (!StringUtils.startsWithIgnoreCase(header, AUTHENTICATION_SCHEME_BASIC)) {
        return null;
    }

    if (header.equalsIgnoreCase(AUTHENTICATION_SCHEME_BASIC)) {
        throw new BadCredentialsException("Empty basic authentication token");
    }

    byte[] base64Token = header.substring(6).getBytes(StandardCharsets.UTF_8);

    /* Decode the encoded username and password */
    byte[] decoded = decode(base64Token);
    String token = new String(decoded, getCredentialsCharset(request));

    int delim = token.indexOf(":");
    ...
}
```

### Why in the `Authorization` header, not in the request body or elsewhere?

1. **Standard:** as per the HTTP standardisation (**RFC 7617**) this format is accepted, so it is universally understood by APIs and clients. Otherwise some would send it in headers, some in the body, and it would be difficult to deal with multiple APIs and clients.
2. **Security:** web servers sometimes **log the request body** for debugging or analytics, but **headers are typically not logged.** That reduces the risk of exposing the client's username and password.
3. **Support for all HTTP requests:** apart from POST and PUT, there are requests like **GET** which do not accept a request body. With headers, credentials can be sent **consistently** for such APIs too.

## 3. The flow

If the form based authentication flow ([35](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/35_Security_Part3_Form_Based_Authentication_Notes.md)) is understood properly, this one is very similar. Within the Security Filter Chain:

![Basic flow](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/36_Security_Part4_Basic_Authentication_Notes-01.png)

1. `BasicAuthenticationFilter` decodes the header and builds an **unauthenticated `UsernamePasswordAuthenticationToken`.**
2. `AuthenticationManager` / `ProviderManager` hands it to `DaoAuthenticationProvider`, which loads the user via `UserDetailsService` and checks the password with the `PasswordEncoder`.
3. The authenticated token goes into the `SecurityContext` **for this request only.**
4. The request continues to authorization and the controller. **No session is created, no cookie is returned** (verified: no `Set-Cookie`).
5. The next request has to do **everything again.**

## 4. Implementation

`pom.xml`:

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

`application.properties`:

```properties
# creating username and password and assigning the ROLE to the user
spring.security.user.name=user
spring.security.user.password=pass
spring.security.user.roles=ADMIN,USER
```

```java
@Configuration
@EnableWebSecurity
public class SecurityConfig {

    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {

        http.authorizeHttpRequests(auth -> auth
                /* added for authorization */
                .requestMatchers("/api/users").hasAnyRole("USER")
                .anyRequest().authenticated())
            .sessionManagement(session -> session
                /* it is a stateless method */
                .sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            /* since it is stateless, CSRF is not required */
            .csrf(csrf -> csrf.disable())
            /* basic authentication method to be used */
            .httpBasic(Customizer.withDefaults());

        return http.build();
    }
}
```

Verified results:

| Request | Result |
|---|---|
| `GET /api/users` with no header | `401 Unauthorized` and `WWW-Authenticate: Basic realm="Realm"` (this header makes browsers show their login popup) |
| with `Authorization: Basic ...` of a user with `ROLE_USER` | `200` |
| with wrong password | `401` |
| with a valid user but without the required role (for example only `ROLE_ADMIN`) | `403 Forbidden` |

**Authorization works exactly as in form login:** the `AuthorizationFilter` compares the roles in the `SecurityContext` with what the endpoint needs ([35](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/35_Security_Part3_Form_Based_Authentication_Notes.md)).

## 5. Disadvantages of Basic Authentication

1. **Credentials are sent in every request.** If HTTPS is not enforced, they can be intercepted and decoded.
2. If credentials are compromised, **the only way is to change the credentials** (there is nothing smaller to revoke).
3. **Not suitable for large scale applications,** as sending credentials with every request is extra overhead:
   a. The **request size increases** because of the `Authorization` header.
   b. **Extra work** like decoding, hashing the incoming password (bcrypt is deliberately slow), fetching the username and password from the DB, comparing, and so on, **on every request.**
   c. A **DB lookup** to fetch user details, which also increases latency.

That is why **token based** authentication (JWT, [37](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/37_Security_Part5_JWT_Basics_Notes.md)) exists: authenticate once, then carry a signed token.

**In simple words:** Basic authentication is showing your ID card at every door. It needs no memory on the server, but you hand over your real credentials every time, and the guard does the slow ID check every time.

---

<!-- nav -->
⬅ [35 Spring Boot – Security, Part 3: Form Based Authentication and Role Based Access](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/35_Security_Part3_Form_Based_Authentication_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [37 Spring Boot – Security, Part 5: JWT Basics](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/37_Security_Part5_JWT_Basics_Notes.md) ➡
<!-- nav -->
