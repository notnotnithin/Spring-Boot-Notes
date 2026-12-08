# Spring Boot – Security, Part 1: Setup and Architecture (Spring Boot #33)

<!-- nav -->
⬅ [32 Spring Boot – Common Web Attacks: CSRF, XSS, CORS, SQL Injection](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/32_Attacks_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [34 Spring Boot – Security, Part 2: User Creation and Password Encoding](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/34_Security_Part2_User_Creation_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1mBC4cBF9CIoEhBEPJMQuNkymocGcvyJ6/view?usp=drive_link (typed notes), handwritten Security notes https://drive.google.com/file/d/141vCj7skqYhz12hdTGAyYns6Kw1CFCvG/view?usp=drive_link (covering Security Parts 1 to 9), whose architecture diagram and step numbering are used below.

## 1. Why Spring Security

There are various types of attacks ([32 Attacks](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/32_Attacks_Notes.md)): CSRF, CORS issues, SQL injection and XSS. To protect our resources from them we need proper:

- **Authentication:** verify **who you are.**
- **Authorization:** check **what you are allowed to do.**

That is where **Spring Boot Security** comes into the picture.

## 2. Architecture of Spring Security

In [18 Filters vs Interceptors](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/18_Filters_vs_Interceptors_Notes.md) we saw what filters are and where exactly they fit: the servlet container (Tomcat) runs a **chain of filters** before the `DispatcherServlet`. Spring Security adds **one filter into that chain (the `SecurityFilterChain`)**, and inside it there is a chain of **security filters.**

![Where Spring Security sits](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/33_Security_Part1_Setup_and_Architecture_Notes-01.png)

Within the Security Filter Chain, the flow is:

![Authentication architecture](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/33_Security_Part1_Setup_and_Architecture_Notes-02.png)

| # | Step |
|---|---|
| **A** | An **authentication filter** of the Security Filter Chain (for example `UsernamePasswordAuthenticationFilter`, `BasicAuthenticationFilter`, or our own JWT filter) picks the credentials from the request (username/password, session id, token, ...) and creates an **`Authentication` object** that is **not yet authenticated.** |
| **1** | It passes this authenticate request to the **`AuthenticationManager`** (an interface; the default implementation is **`ProviderManager`**). The manager has the knowledge that "a request is coming through this filter". |
| **2** | `ProviderManager` **delegates** the authentication to an **`AuthenticationProvider`** (also an interface). It holds a **list** of providers: it calls each provider's `supports(...)` with the `Authentication` object's class and uses the provider that can handle it: `DaoAuthenticationProvider` (username/password), a `JWTAuthenticationProvider` (custom), `OAuth2LoginAuthenticationProvider` / `OidcAuthorizationCodeAuthenticationProvider` (OAuth), and so on. |
| **3** | `DaoAuthenticationProvider` loads the user through the **`UserDetailsService`** (`InMemoryUserDetailsManager` keeps username/passwords in memory, `JdbcUserDetailsManager` in a DB, or our own implementation) and verifies the password with the **`PasswordEncoder`** (the stored password is hashed at registration time; the incoming one is hashed and compared). |
| **4** | The provider returns a **fully authenticated `Authentication` object** (authenticated = true, with the user's authorities) back through the manager to the filter, which **stores it in the `SecurityContext`** (`SecurityContextHolder`). Later filters, in particular the **`AuthorizationFilter`,** and our code (`SecurityContextHolder.getContext().getAuthentication()`) read it from there. |

Each component has **one job:**

| Component | Role |
|---|---|
| Security filter | read credentials from the request |
| `AuthenticationManager` / `ProviderManager` | pick the provider that can handle this kind of `Authentication` |
| `AuthenticationProvider` | do the actual check |
| `UserDetailsService` | find the user (where users live) |
| `PasswordEncoder` | hash and compare passwords |
| `SecurityContext` | hold who is logged in for the current request |

Statelessness decides **what happens after step 4:** with **form login (stateful)** the `SecurityContext` is saved in the HTTP session and a `JSESSIONID` goes to the client; with **Basic, JWT (stateless)** nothing is saved, the credentials or token come with every request ([35](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/35_Security_Part3_Form_Based_Authentication_Notes.md), [36](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/36_Security_Part4_Basic_Authentication_Notes.md), [37](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/37_Security_Part5_JWT_Basics_Notes.md)).

## 3. Dependencies

If a Spring Boot project is already present, add:

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <!--
      Provides core features like:
        Authentication
        Authorization
        Security filters etc.
    -->
    <artifactId>spring-boot-starter-security</artifactId>
</dependency>

<dependency>
    <groupId>org.springframework.session</groupId>
    <!--
      Enable persistent session management
      using a relational DB (optional)
    -->
    <artifactId>spring-session-jdbc</artifactId>
</dependency>
```

If you are setting up a **new** Spring Boot project, go to Spring Initializr (`start.spring.io`) and add the **Spring Web** and **Spring Security** dependencies. To persist sessions in a relational DB add `spring-session-jdbc` to the `pom.xml` as above.

## 4. What we will see, one by one

An end to end flow with an example for each **authentication and authorization mechanism:**

1. **Form login** (stateful), see [35](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/35_Security_Part3_Form_Based_Authentication_Notes.md)
2. **Basic authentication** (stateless), see [36](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/36_Security_Part4_Basic_Authentication_Notes.md)
3. **JWT** (stateless), see [37](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/37_Security_Part5_JWT_Basics_Notes.md) and [38](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/38_Security_Part6_JWT_Implementation_Notes.md)
4. **OAuth2**, see [39](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/39_Security_Part7_OAuth_and_OIDC_Notes.md) and [40](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/40_Security_Part8_OAuth_Login_Implementation_Notes.md)
   - Authorization Code (stateful or stateless)
   - Client Credentials (stateless)
   - Password grant (stateless)
5. **API key authentication** (stateless)
6. and so on.

But first the first step of any of them: **users must exist** ([34 User Creation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/34_Security_Part2_User_Creation_Notes.md)). And **authorization** (roles and permissions) at the filter level and with annotations: [35](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/35_Security_Part3_Form_Based_Authentication_Notes.md) and [41 Method Security](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/41_Security_Part9_Method_Security_Notes.md).

**In simple words:** a security guard (the filter) asks for your ID, hands it to a manager, who finds the right verifier (the provider) for that kind of ID; the verifier checks it against the register of people (the UserDetailsService, with the password encoder as its lie detector); and the result, "this is Alice, a USER", is pinned on a board (SecurityContext) that every later check reads.

---

<!-- nav -->
⬅ [32 Spring Boot – Common Web Attacks: CSRF, XSS, CORS, SQL Injection](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/32_Attacks_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [34 Spring Boot – Security, Part 2: User Creation and Password Encoding](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/34_Security_Part2_User_Creation_Notes.md) ➡
<!-- nav -->
