# Spring Boot – Security, Part 8: OAuth2 Login Implementation, Stateful and Stateless (Spring Boot #40)

<!-- nav -->
⬅ [39 Spring Boot – Security, Part 7: OAuth 2.0 vs OIDC and Registering the Client](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/39_Security_Part7_OAuth_and_OIDC_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [41 Spring Boot – Security, Part 9: Role Based Authorization with Annotations (Method Security)](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/41_Security_Part9_Method_Security_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1KyVQvaGbSFeMAl9cVgY27Zwgy68UevSn/view?usp=drive_link (the same single Drive file as [39 OAuth and OIDC](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/39_Security_Part7_OAuth_and_OIDC_Notes.md), second half), the GitLab repository `interviewcodingpractise` (`learningspringboot/OAuth`: `SecurityConfigForOAuth`, `CustomOAuth2SuccessHandler`, `OAuthValidationFilter`, `OAuthTokenValidatorUtil`, `UserDetailsController`, https://gitlab.com/shrayansh8/interviewcodingpractise/-/tree/main/src/main/java/com/conceptandcoding/learningspringboot/OAuth), plus the handwritten Security notes https://drive.google.com/file/d/141vCj7skqYhz12hdTGAyYns6Kw1CFCvG/view?usp=drive_link. This part needs a real provider account (Auth0 / GitLab) to run, so the code is as taught and as in the repository; the Spring Security filter and provider names come from the video's debugger walk through.

Prerequisite: [39 OAuth 2.0 vs OIDC and client registration](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/39_Security_Part7_OAuth_and_OIDC_Notes.md).

## 1. The minimal setup: `oauth2Login`

With only the `pom.xml` dependency, the `application.properties` of [39](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/39_Security_Part7_OAuth_and_OIDC_Notes.md) and this configuration, **the complete OAuth2 flow runs:**

```java
@Configuration
@EnableWebSecurity
public class SecurityConfig {

    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {

        http.authorizeHttpRequests(auth -> auth
                .anyRequest().authenticated())
            .csrf(csrf -> csrf.disable())
            .oauth2Login(Customizer.withDefaults());

        return http.build();
    }
}
```

A basic controller just for testing:

```java
@RestController
public class UserDetailsController {

    @GetMapping("/")
    public String defaultHomePageMethod() {
        return "hello, you are logged in";
    }

    @GetMapping("/users")
    public String getUsersDetails() {
        return "fetched the details of users successfully";
    }
}
```

**Notice that we have not created any user in our Spring Boot application.** The identity comes from the provider.

Let us try:

1. Start the application and type `localhost:8080`: it takes us to the **`/login`** page, which lists the configured providers ("Login with OAuth 2.0": Auth0, GitLab).
2. Click the Auth0 link: it **redirects to the Auth0 login page.**
3. Sign in at Auth0 and give the **consent:** we are **logged in.**
4. If we now try any other API (`/users`) from the browser, we do not have to sign in again.

**What? With just `pom.xml`, `application.properties` and the `SecurityConfig` changes we ran the complete OAuth2 flow.** Yes: Spring Boot Security provides the complete OAuth2 functionality, we do not have to code it.

### The twist: Postman

When we access `/users` through **Postman** (not through the browser), we are taken **back to the login page.** Why?

## 2. What happens inside (the authorization code flow in Spring Security)

![OAuth login flow](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/40_Security_Part8_OAuth_Login_Implementation_Notes-01.png)

1. `GET localhost:8080` (not authenticated). **`DefaultLoginPageGeneratingFilter`** generates the login page that **returns the list of the supported authorization servers** (built from the registrations in `application.properties`).
2. The user clicks one of them. The request goes to **`/oauth2/authorization/{registration_id}`** (the `registration_id` is `auth0` or `gitlab`, what we named in `application.properties`).
3. **`OAuth2AuthorizationRequestRedirectFilter`** builds the authorization request and **redirects the user to the authorization server's authorize URI** with `client_id`, `scope`, `redirect_uri`, `response_type=code` and a `state`.
4. The user signs in and consents at the authorization server. The authorization server **redirects to** `http://localhost:8080/login/oauth2/code/{registration_id}?code=...&state=...` (the redirect URI).
5. **`OAuth2LoginAuthenticationFilter`** handles that URL: `attemptAuthentication` creates an `Authentication` object (an `OAuth2LoginAuthenticationToken`) and calls the **`AuthenticationManager`.**
6. The manager picks the provider: since the scope has **`openid`,** it is the **`OidcAuthorizationCodeAuthenticationProvider`** (without `openid` it would be `OAuth2LoginAuthenticationProvider`, a plain OAuth2 login). It **invokes the token URI** of the authorization server (the **back channel,** with the client id and secret) to exchange the **code** for the **access token and the ID token.**
7. It **validates the ID token** (signature with the provider's keys, issuer, expiry), builds the authenticated principal (an `OidcUser`), and returns it to the filter.
8. On success, the `OAuth2LoginAuthenticationFilter` saves the authenticated client (`OAuth2AuthorizedClient`) and the `Authentication` in the `SecurityContext`, and **creates an HTTP session** to remember it (default `SavedRequestAwareAuthenticationSuccessHandler` redirects to the page that was requested, or `/`).

## 3. Why Postman asks to log in again: stateful by default

**Spring Boot assumes that the OAuth2 login will be done in a browser,** so by default it **creates a SESSION** and the browser keeps the `JSESSIONID` cookie. From Postman, the session id cookie is not set, so it asks for login again.

Also, when a session is set, **it might not validate the token with each request** until the session is valid. So it is possible that the **ID token becomes invalid but the session is still active,** and **this makes OAuth stateful.**

**How to fix it? Make it stateless and return the ID token in the response.** With each request, the client passes the token, and we validate the token.

## 4. Making it stateless

### 4.1 Return the ID token after login: a custom success handler

`OAuth2LoginAuthenticationFilter`'s parent class has the method **`onAuthenticationSuccess()`** at the end, which by default does some cleanup (and redirects). We **override** it with our own `AuthenticationSuccessHandler` and **put the ID token in the response body:**

```java
@Component
public class CustomOAuth2SuccessHandler implements AuthenticationSuccessHandler {

    private final OAuth2AuthorizedClientService clientService;

    @Autowired
    public CustomOAuth2SuccessHandler(OAuth2AuthorizedClientService clientService) {
        this.clientService = clientService;
    }

    @Override
    public void onAuthenticationSuccess(HttpServletRequest request, HttpServletResponse response,
                                        Authentication authentication) throws IOException {

        OAuth2AuthenticationToken authToken = (OAuth2AuthenticationToken) authentication;
        OAuth2AuthorizedClient client = clientService.loadAuthorizedClient(
                authToken.getAuthorizedClientRegistrationId(), authToken.getName());

        if (client != null) {
            String idToken = null;
            if (authToken.getPrincipal() instanceof OidcUser) {
                OidcUser oidcUser = (OidcUser) authToken.getPrincipal();
                idToken = oidcUser.getIdToken().getTokenValue();
            }

            // send the token in the response (JSON)
            response.setContentType("application/json");
            response.getWriter().write("{ \"id_token\": \"" + idToken + "\" }");
            response.getWriter().flush();
        } else {
            response.sendError(HttpServletResponse.SC_UNAUTHORIZED, "Authorization failed");
        }
    }
}
```

### 4.2 Stateless session policy and the success handler

```java
@Configuration
@EnableWebSecurity
public class SecurityConfig {

    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http,
                                                   CustomOAuth2SuccessHandler successHandler) throws Exception {

        http.authorizeHttpRequests(auth -> auth
                .anyRequest().authenticated())
            .sessionManagement(session -> session
                .sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .csrf(csrf -> csrf.disable())
            .oauth2Login(oauth -> oauth
                .successHandler(successHandler));

        return http.build();
    }
}
```

Start the application and authorize from the authorization server: the browser shows `{ "id_token": "eyJ..." }`.

## 5. Validating the token on every request

Now only one task is left: the **client passes this token with every request, and we have to verify it.** Create a **new filter** to validate the token:

```java
public class OAuthValidationFilter extends OncePerRequestFilter {

    private final OAuthTokenValidatorUtil tokenValidatorUtil;

    @Autowired
    public OAuthValidationFilter(OAuthTokenValidatorUtil tokenValidatorUtil) {
        this.tokenValidatorUtil = tokenValidatorUtil;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request,
                                    HttpServletResponse response,
                                    FilterChain filterChain) throws ServletException, IOException {

        String token = extractJwtFromRequest(request);

        if (token != null) {
            String username = tokenValidatorUtil.isTokenValid(token);
            if (StringUtil.isNullOrEmpty(username)) {
                response.sendError(HttpServletResponse.SC_UNAUTHORIZED, "Invalid or expired token");
                return;
            }

            Authentication auth = new UsernamePasswordAuthenticationToken(username, null, List.of());
            SecurityContextHolder.getContext().setAuthentication(auth);
        }

        filterChain.doFilter(request, response);
    }

    private String extractJwtFromRequest(HttpServletRequest request) {
        String bearerToken = request.getHeader("Authorization");
        if (bearerToken != null && bearerToken.startsWith("Bearer ")) {
            return bearerToken.substring(7);
        }
        return null;
    }
}
```

A utility class just to validate the token: it reads the **issuer (`iss`)** from the token's payload, builds a `JwtDecoder` for that issuer (it downloads the issuer's public keys, from its discovery document, and verifies the signature, expiry and issuer), and returns the `sub` claim:

```java
@Component
public class OAuthTokenValidatorUtil {

    public String isTokenValid(String accessToken) {

        String issuer = getIssuerIdFromToken(accessToken);
        JwtDecoder decoder = JwtDecoders.fromIssuerLocation(issuer);
        Jwt jwt = decoder.decode(accessToken);

        if (jwt != null) {
            return (String) jwt.getClaims().get("sub");
        }
        return null;
    }

    public static String getIssuerIdFromToken(String jwtToken) {
        try {
            String[] parts = jwtToken.split("\\.");
            if (parts.length < 2) {
                throw new IllegalArgumentException("Invalid JWT token.");
            }

            String payloadJson = new String(Base64.getUrlDecoder().decode(parts[1]));
            ObjectMapper mapper = new ObjectMapper();
            Map<String, Object> payloadMap = mapper.readValue(payloadJson, Map.class);
            String iss = (String) payloadMap.get("iss");
            return iss;
        } catch (Exception e) {
            e.printStackTrace();
            return null;
        }
    }
}
```

> **Security caution:** this util trusts the token's own `iss` claim to decide where to fetch the keys. An attacker could set `iss` to a server they control, so in a real application **allow only your configured issuers** (`JwtDecoders.fromIssuerLocation(<configured issuer>)`) or use Spring's resource server support (`spring-boot-starter-oauth2-resource-server` with `spring.security.oauth2.resourceserver.jwt.issuer-uri`), which validates the issuer properly. Also an `ID token` is meant for the client app; an API normally validates an **access token** (the same JWT technique applies).

Final security configuration (the validation filter before `UsernamePasswordAuthenticationFilter`):

```java
@Configuration
@EnableWebSecurity
public class SecurityConfig {

    @Autowired
    private OAuthTokenValidatorUtil tokenValidatorUtil;

    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http,
                                                   CustomOAuth2SuccessHandler successHandler) throws Exception {

        http.authorizeHttpRequests(auth -> auth
                .anyRequest().authenticated())
            .sessionManagement(session -> session
                .sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .csrf(csrf -> csrf.disable())
            .oauth2Login(oauth -> oauth
                .successHandler(successHandler))
            .addFilterBefore(new OAuthValidationFilter(tokenValidatorUtil),
                             UsernamePasswordAuthenticationFilter.class);

        return http.build();
    }
}
```

Now from Postman: log in once in the browser, copy the `id_token`, call `/users` with `Authorization: Bearer <id_token>` and it works, with **no session** involved.

## 6. Stateful vs stateless OAuth login

| | Default `oauth2Login` | Stateless version |
|---|---|---|
| After login | HTTP session (`JSESSIONID`) | ID token in the response |
| Next requests | session cookie | `Authorization: Bearer <token>` |
| Token validated on every request | **no** (until the session ends) | **yes** (signature and expiry) |
| Works from Postman / mobile / SPA | awkward | **yes** |
| Typical for | server rendered web apps | APIs and single page apps |

## 7. Other OAuth2 grant types

Mentioned in the video's list ([33](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/33_Security_Part1_Setup_and_Architecture_Notes.md)): **Authorization Code** (this part; stateful or stateless), **Client Credentials** (service to service, the client authenticates with its id and secret, stateless) and **Password grant** (legacy). In Spring they are configured with `spring.security.oauth2.client.registration.<id>.authorization-grant-type=client_credentials` (and used through `WebClient` / `RestClient` with an OAuth2 client interceptor), or on the API side with the **resource server** support.

**In simple words:** we hand the login to someone else (Auth0, GitLab). Spring's built in filters do the redirect dance for us. By default we then get a normal session, which is awkward for APIs, so we swap it for a token: return the ID token after login and check it on every request.

---

<!-- nav -->
⬅ [39 Spring Boot – Security, Part 7: OAuth 2.0 vs OIDC and Registering the Client](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/39_Security_Part7_OAuth_and_OIDC_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [41 Spring Boot – Security, Part 9: Role Based Authorization with Annotations (Method Security)](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/41_Security_Part9_Method_Security_Notes.md) ➡
<!-- nav -->
