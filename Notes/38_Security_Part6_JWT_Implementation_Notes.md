# Spring Boot – Security, Part 6: JWT Authentication Implementation (Spring Boot #38)

<!-- nav -->
⬅ [37 Spring Boot – Security, Part 5: JWT Basics](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/37_Security_Part5_JWT_Basics_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [39 Spring Boot – Security, Part 7: OAuth 2.0 vs OIDC and Registering the Client](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/39_Security_Part7_OAuth_and_OIDC_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/14GgIwnzFW50cSV4mx_hcU2Vd8gHPAeXN/view?usp=drive_link (main), the code in the GitLab repository `interviewcodingpractise` (`learningspringboot/JWT`, https://gitlab.com/shrayansh8/interviewcodingpractise/-/tree/main/src/main/java/com/conceptandcoding/learningspringboot/JWT), plus the handwritten Security notes https://drive.google.com/file/d/141vCj7skqYhz12hdTGAyYns6Kw1CFCvG/view?usp=drive_link (covering Security Parts 1 to 9). The repository's JWT package was compiled and run on Spring Boot 3.5 (register, generate token, call a protected API, tampered and garbage tokens, refresh); the outputs below are from that run.

Prerequisite: [37 JWT Basics](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/37_Security_Part5_JWT_Basics_Notes.md) and the architecture in [33](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/33_Security_Part1_Setup_and_Architecture_Notes.md).

## 1. JWT authentication in a nutshell

It is a **stateless** authentication method: the server keeps no session. A JWT has three parts, **`HEADER.PAYLOAD.SIGNATURE`:**

- **Header:** metadata about the token, including the algorithm used (HMAC, RSA, ...).
- **Payload:** the claims (user details like user id, role, expiry time).
- **Signature:** ensures **token integrity** (prevents tampering). Any change in the payload, like role from `user` to `admin`, makes the recalculated signature differ from the original.

**Steps we follow:**

1. User creation
2. Token generation
3. Token validation
4. Refresh token

![JWT filters](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/38_Security_Part6_JWT_Implementation_Notes-01.png)

## 2. First: user creation (dynamic)

The `/api/user-register` API: we create a user (with username, password and role). We have already seen this in [34](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/34_Security_Part2_User_Creation_Notes.md).

```java
@RestController
@RequestMapping("/api")
public class UserController {

    @Autowired
    UserRegisterEntityService userRegisterEntityService;

    @Autowired
    PasswordEncoder passwordEncoder;

    /* using this API to register the user into the system: username, password, role */
    @PostMapping("/user-register")
    public ResponseEntity<String> register(@RequestBody UserRegisterEntity userRegisterDetails) {

        // hash the password before saving
        userRegisterDetails.setPassword(
            passwordEncoder.encode(userRegisterDetails.getPassword())
        );

        userRegisterEntityService.save(userRegisterDetails);

        return ResponseEntity.ok("User registered successfully!");
    }

    @GetMapping("/users")
    public String getUsersDetails() {
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        return "fetched user details successfully";
    }
}
```

```java
@Entity
@Table(name = "user_register")
public class UserRegisterEntity implements UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(unique = true, nullable = false)
    private String username;

    @Column(nullable = false)
    private String password;

    private String role;

    @Override
    public Collection<? extends GrantedAuthority> getAuthorities() {
        return List.of(new SimpleGrantedAuthority(role));
    }
    // getters and setters, isEnabled() etc. return true
}

@Service
public class UserRegisterEntityService implements UserDetailsService {

    @Autowired
    private UserRegisterEntityRepository userAuthEntityRepository;

    @Override
    public UserDetails loadUserByUsername(String username) throws UsernameNotFoundException {
        return userAuthEntityRepository.findByUsername(username)
                .orElseThrow(() -> new UsernameNotFoundException("user not found"));
    }

    public UserDetails save(UserRegisterEntity userRegisterEntity) {
        return userAuthEntityRepository.save(userRegisterEntity);
    }
}

public interface UserRegisterEntityRepository extends JpaRepository<UserRegisterEntity, Long> {
    Optional<UserRegisterEntity> findByUsername(String username);
}
```

The first security configuration (registration is public, everything else needs authentication, stateless, CSRF off):

```java
@Configuration
@EnableWebSecurity
public class SecurityConfig {

    @Bean
    public PasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder();
    }

    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {

        http.authorizeHttpRequests(auth -> auth
                .requestMatchers("/api/user-register").permitAll()
                .anyRequest().authenticated())
            .sessionManagement(session -> session
                .sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .csrf(csrf -> csrf.disable());

        return http.build();
    }
}
```

## 3. Second: token generation, `POST /generate-token`

The user passes the **username and password.** If the details match, **we generate a JWT and return it.**

**Spring Boot does not provide any default implementation for JWT authentication,** because different applications have different requirements about:

- **Payload** (some put only the username, some put the id, etc.)
- **Signing algorithm** (some want RSA, some HMAC)
- **Token refreshing strategy** (some need it, some do not)

The onus is on the engineer to implement it, that is why there is no 1 solution. We will stick to the **security framework** only.

### Quick recap of the architecture

Notice one behaviour in the flow: the **security filter creates an `Authentication` object** from the request (username/password, session id, token, ...), but **it does not know which `AuthenticationProvider` can handle it.** The **`AuthenticationManager` holds a list of providers;** it calls the **`supports(...)`** method of each provider with the `Authentication` object's class and checks who can handle it. Framework code (`ProviderManager`):

```java
@Override
public Authentication authenticate(Authentication authentication) throws AuthenticationException {

    Class<? extends Authentication> toTest = authentication.getClass();
    ...
    /* iterating over the list of AuthenticationProviders */
    for (AuthenticationProvider provider : getProviders()) {

        /* calls the "supports" method and checks if this provider can handle the incoming request */
        if (!provider.supports(toTest)) {
            continue;
        }
        ...
        try {
            /* if yes, only then it calls its authenticate method */
            result = provider.authenticate(authentication);
            if (result != null) {
                copyDetails(authentication, result);
                break;
            }
        } ...
    }
}
```

and `DaoAuthenticationProvider` says it only supports username/password tokens:

```java
@Override
public boolean supports(Class<?> authentication) {
    return (UsernamePasswordAuthenticationToken.class.isAssignableFrom(authentication));
}
```

**For JWT we enhance this** with:

1. Add **our custom filter.**
2. The custom filter creates an object of a **custom `Authentication` class.**
3. Create a **custom `AuthenticationProvider`** and add it to the `AuthenticationManager`'s provider list.
4. When the manager gets our custom `Authentication` object it checks all the providers, and **only our provider's `supports` returns true,** so the request goes to our provider.

### Code for token generation

Dependencies:

```xml
<dependency>
    <groupId>io.jsonwebtoken</groupId>
    <artifactId>jjwt-api</artifactId>
    <version>0.12.6</version>
</dependency>
<dependency>
    <groupId>io.jsonwebtoken</groupId>
    <artifactId>jjwt-impl</artifactId>
    <version>0.12.6</version>
    <scope>runtime</scope>
</dependency>
<dependency>
    <groupId>io.jsonwebtoken</groupId>
    <artifactId>jjwt-jackson</artifactId>   <!-- required for JSON processing -->
    <version>0.12.6</version>
    <scope>runtime</scope>
</dependency>
```

In token generation the user passes username and password and we match them against the stored ones. This is exactly what `DaoAuthenticationProvider` does, so **we reuse it.** If matched, we generate the token.

```java
public class JWTAuthenticationFilter extends OncePerRequestFilter {

    private final AuthenticationManager authenticationManager;
    private final JWTUtil jwtUtil;

    public JWTAuthenticationFilter(AuthenticationManager authenticationManager, JWTUtil jwtUtil) {
        this.authenticationManager = authenticationManager;
        this.jwtUtil = jwtUtil;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request,
                                    HttpServletResponse response,
                                    FilterChain filterChain) throws ServletException, IOException {

        if (!request.getServletPath().equals("/generate-token")) {
            filterChain.doFilter(request, response);
            return;
        }

        ObjectMapper objectMapper = new ObjectMapper();
        LoginRequest loginRequest = objectMapper.readValue(request.getInputStream(), LoginRequest.class);

        /*
          I am specifically using this Authentication object, so that
          DaoAuthenticationProvider can handle it.
        */
        UsernamePasswordAuthenticationToken authToken =
                new UsernamePasswordAuthenticationToken(loginRequest.getUsername(), loginRequest.getPassword());

        Authentication authResult = authenticationManager.authenticate(authToken);

        if (authResult.isAuthenticated()) {
            String token = jwtUtil.generateToken(authResult.getName(), 15);     // 15 min
            response.setHeader("Authorization", "Bearer " + token);
        }
    }
}

public class LoginRequest {
    private String username;
    private String password;
    // getters and setters
}
```

The utility that builds and checks the token:

```java
@Component
public class JWTUtil {

    private static final String SECRET_KEY = "your-secure-secret-key-min-32bytes";
    private static final Key key = Keys.hmacShaKeyFor(SECRET_KEY.getBytes(StandardCharsets.UTF_8));

    // generate JWT token
    public String generateToken(String username, long expiryMinutes) {
        return Jwts.builder()
                .setSubject(username)
                .setIssuedAt(new Date())
                .setExpiration(new Date(System.currentTimeMillis() + expiryMinutes * 60 * 1000)) // in milliseconds
                .signWith(key, SignatureAlgorithm.HS256)
                .compact();
    }

    public String validateAndExtractUsername(String token) {
        try {
            return Jwts.parser()
                    .setSigningKey(key)
                    .build()
                    .parseClaimsJws(token)
                    .getBody()
                    .getSubject();
        } catch (JwtException e) {
            return null;          // invalid or expired JWT
        }
    }
}
```

(The secret must be at least 32 bytes for HS256, and in a real application it comes from configuration or a secrets manager, never hard coded.)

Security configuration:

```java
@Configuration
@EnableWebSecurity
public class SecurityConfig {

    private JWTUtil jwtUtil;
    private UserDetailsService userDetailsService;

    @Autowired
    public SecurityConfig(JWTUtil jwtUtil, UserDetailsService userDetailsService) {
        this.jwtUtil = jwtUtil;
        this.userDetailsService = userDetailsService;
    }

    @Bean
    public DaoAuthenticationProvider daoAuthenticationProvider() {
        DaoAuthenticationProvider provider = new DaoAuthenticationProvider();
        provider.setUserDetailsService(userDetailsService);
        provider.setPasswordEncoder(passwordEncoder());
        return provider;
    }

    @Bean
    public PasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder();
    }

    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http,
                                                   AuthenticationManager authenticationManager,
                                                   JWTUtil jwtUtil) throws Exception {

        // authentication filter responsible for login
        JWTAuthenticationFilter jwtAuthFilter = new JWTAuthenticationFilter(authenticationManager, jwtUtil);

        http.authorizeHttpRequests(auth -> auth
                .requestMatchers("/api/user-register").permitAll()
                .anyRequest().authenticated())
            .sessionManagement(session -> session
                .sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .csrf(csrf -> csrf.disable())
            .addFilterBefore(jwtAuthFilter, UsernamePasswordAuthenticationFilter.class);   // generate token filter

        return http.build();
    }
}
```

`POST /generate-token` with `{"username":"bob","password":"pw"}` returns the header `Authorization: Bearer eyJhbGciOiJIUzI1NiJ9....` (verified; a wrong password gave `403`).

## 4. Third: token validation

Now, if the user tries to access any restricted resource they must pass the token in the `Authorization` header: `Authorization: Bearer <token>`.

**Validation filter** (reads the token from the header and asks the `AuthenticationManager`):

```java
public class JwtValidationFilter extends OncePerRequestFilter {

    private final AuthenticationManager authenticationManager;

    public JwtValidationFilter(AuthenticationManager authenticationManager) {
        this.authenticationManager = authenticationManager;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request,
                                    HttpServletResponse response,
                                    FilterChain filterChain) throws ServletException, IOException {

        String token = extractJwtFromRequest(request);

        if (token != null) {
            JwtAuthenticationToken authenticationToken = new JwtAuthenticationToken(token);

            Authentication authResult = authenticationManager.authenticate(authenticationToken);

            if (authResult.isAuthenticated()) {
                SecurityContextHolder.getContext().setAuthentication(authResult);
            }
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

**Custom `Authentication` class** (a different type, so only our provider will match it):

```java
public class JwtAuthenticationToken extends AbstractAuthenticationToken {

    private final String token;

    public JwtAuthenticationToken(String token) {
        super(null);
        this.token = token;
        setAuthenticated(false);
    }

    public String getToken() { return token; }

    @Override
    public Object getCredentials() { return token; }

    @Override
    public Object getPrincipal() { return null; }
}
```

**Custom `AuthenticationProvider`:**

```java
public class JWTAuthenticationProvider implements AuthenticationProvider {

    private JWTUtil jwtUtil;
    private UserDetailsService userDetailsService;

    public JWTAuthenticationProvider(JWTUtil jwtUtil, UserDetailsService userDetailsService) {
        this.jwtUtil = jwtUtil;
        this.userDetailsService = userDetailsService;
    }

    @Override
    public Authentication authenticate(Authentication authentication) throws AuthenticationException {

        String token = ((JwtAuthenticationToken) authentication).getToken();

        String username = jwtUtil.validateAndExtractUsername(token);
        if (username == null) {
            throw new BadCredentialsException("Invalid JWT Token");
        }

        UserDetails userDetails = userDetailsService.loadUserByUsername(username);
        return new UsernamePasswordAuthenticationToken(
                userDetails,
                null,
                userDetails.getAuthorities()
        );
    }

    @Override
    public boolean supports(Class<?> authentication) {
        return JwtAuthenticationToken.class.isAssignableFrom(authentication);
    }
}
```

**Register the provider and the filters** (`AuthenticationManager` bean with both providers):

```java
@Bean
public JWTAuthenticationProvider jwtAuthenticationProvider() {
    return new JWTAuthenticationProvider(jwtUtil, userDetailsService);
}

@Bean
public AuthenticationManager authenticationManager() {
    return new ProviderManager(Arrays.asList(
            daoAuthenticationProvider(),
            jwtAuthenticationProvider()
    ));
}

@Bean
public SecurityFilterChain securityFilterChain(HttpSecurity http,
                                               AuthenticationManager authenticationManager,
                                               JWTUtil jwtUtil) throws Exception {

    // authentication filter responsible for login
    JWTAuthenticationFilter jwtAuthFilter = new JWTAuthenticationFilter(authenticationManager, jwtUtil);

    // validation filter for checking the JWT in every request
    JwtValidationFilter jwtValidationFilter = new JwtValidationFilter(authenticationManager);

    http.authorizeHttpRequests(auth -> auth
            .requestMatchers("/api/user-register").permitAll()
            .anyRequest().authenticated())
        .sessionManagement(session -> session
            .sessionCreationPolicy(SessionCreationPolicy.STATELESS))
        .csrf(csrf -> csrf.disable())
        .addFilterBefore(jwtAuthFilter, UsernamePasswordAuthenticationFilter.class)   // generate token filter
        .addFilterAfter(jwtValidationFilter, JWTAuthenticationFilter.class);          // validate token filter

    return http.build();
}
```

Verified results:

| Request | Result |
|---|---|
| `GET /api/users` without a token | `403` (no entry point is configured, so Spring answers 403, not 401; add an `AuthenticationEntryPoint` returning 401 if you prefer) |
| `GET /api/users` with the valid token | `200 fetched user details successfully` |
| token with the payload replaced (`sub: admin`) and the old signature | `403` (signature mismatch) |
| token `abc.def.ghi` | `403` |

## 5. Fourth: refresh token

Generally **access tokens are short lived** (15 minutes). Once the access token expires, a **refresh token** (generally **long lived,** 7 days) is used to **obtain a new access token without requiring the user to log in again.**

The token generation filter now also issues a refresh token and sets it in an **`HttpOnly` cookie:**

```java
if (authResult.isAuthenticated()) {

    String token = jwtUtil.generateToken(authResult.getName(), 15);        // 15 min
    response.setHeader("Authorization", "Bearer " + token);

    String refreshToken = jwtUtil.generateToken(authResult.getName(), 7 * 24 * 60);   // 7 days

    // Set the refresh token in an HttpOnly cookie.
    // We can also send it in the response body, but then the client has to store it in local storage or in memory.
    Cookie refreshCookie = new Cookie("refreshToken", refreshToken);
    refreshCookie.setHttpOnly(true);               // prevent JavaScript from accessing it
    refreshCookie.setSecure(true);                 // sent only over HTTPS
    refreshCookie.setPath("/refresh-token");       // cookie available only for the refresh endpoint
    refreshCookie.setMaxAge(7 * 24 * 60 * 60);     // 7 days expiry

    response.addCookie(refreshCookie);
}
```

(Verified response header: `Set-Cookie: refreshToken=<jwt>; Max-Age=604800; Path=/refresh-token; Secure; HttpOnly`.)

The refresh filter reads that cookie, validates it through the same `JwtAuthenticationToken` / provider, and returns a new access token:

```java
public class JWTRefreshFilter extends OncePerRequestFilter {

    private final AuthenticationManager authenticationManager;
    private final JWTUtil jwtUtil;

    public JWTRefreshFilter(JWTUtil jwtUtil, AuthenticationManager authenticationManager) {
        this.jwtUtil = jwtUtil;
        this.authenticationManager = authenticationManager;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request,
                                    HttpServletResponse response,
                                    FilterChain filterChain) throws ServletException, IOException {

        if (!request.getServletPath().equals("/refresh-token")) {
            filterChain.doFilter(request, response);
            return;
        }

        String refreshToken = extractJwtFromRequest(request);        // reads the "refreshToken" cookie
        if (refreshToken == null) {
            response.setStatus(HttpServletResponse.SC_UNAUTHORIZED);
            return;
        }

        JwtAuthenticationToken authenticationToken = new JwtAuthenticationToken(refreshToken);
        Authentication authResult = authenticationManager.authenticate(authenticationToken);

        if (authResult.isAuthenticated()) {
            String newToken = jwtUtil.generateToken(authResult.getName(), 15);   // 15 min
            response.setHeader("Authorization", "Bearer " + newToken);
        }
    }

    private String extractJwtFromRequest(HttpServletRequest request) {
        Cookie[] cookies = request.getCookies();
        if (cookies == null) {
            return null;
        }
        String refreshToken = null;
        for (Cookie cookie : cookies) {
            if ("refreshToken".equals(cookie.getName())) {
                refreshToken = cookie.getValue();
            }
        }
        return refreshToken;
    }
}
```

Register the third filter after the validation filter:

```java
JWTRefreshFilter jwtRefreshFilter = new JWTRefreshFilter(jwtUtil, authenticationManager);

http.authorizeHttpRequests(auth -> auth
        .requestMatchers("/api/user-register").permitAll()
        .anyRequest().authenticated())
    .sessionManagement(session -> session.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
    .csrf(csrf -> csrf.disable())
    .addFilterBefore(jwtAuthFilter, UsernamePasswordAuthenticationFilter.class)   // generate token filter
    .addFilterAfter(jwtValidationFilter, JWTAuthenticationFilter.class)           // validate token filter
    .addFilterAfter(jwtRefreshFilter, JwtValidationFilter.class);                 // refresh token filter
```

Verified: `POST /refresh-token` with the cookie returned `200` and a new `Authorization` header; without the cookie `401`.

**Why an `HttpOnly`, `Secure`, narrow `Path` cookie for the refresh token?** It is long lived and powerful, so JavaScript (XSS) must not read it (`HttpOnly`), it must not travel over HTTP (`Secure`), and it should only be sent to the one endpoint that needs it (`Path=/refresh-token`).

## 6. Authorization

It works **exactly the same as in form and basic authentication:** the `AuthorizationFilter` is invoked and matches the **role required for the API** against the **role present for the user** in the `SecurityContext`:

```java
http.authorizeHttpRequests(auth -> auth
        .requestMatchers("/api/user-register").permitAll()
        .requestMatchers("/api/users").hasRole("USER")
        .anyRequest().authenticated())
    ...
```

(`hasRole("USER")` checks for the authority `ROLE_USER`, so the role stored for the user must be `ROLE_USER`. Verified with a user registered with `"role":"ROLE_USER"`.)

## 7. Summary of the JWT pieces

| Piece | Job |
|---|---|
| `JWTUtil` | create and validate (signature and expiry) tokens |
| `JWTAuthenticationFilter` | `/generate-token`: login with username and password, return the token |
| `JwtAuthenticationToken` | an `Authentication` type that carries a raw token |
| `JWTAuthenticationProvider` | `supports(JwtAuthenticationToken)`: validates and loads the user |
| `JwtValidationFilter` | every request: read the Bearer token, authenticate |
| `JWTRefreshFilter` | `/refresh-token`: new access token from the refresh cookie |
| `ProviderManager` with two providers | Dao for login, JWT for tokens |

**In simple words:** log in once with your password and receive a short lived signed pass (the token) plus a long lived renewal slip (the refresh cookie). Every later request shows only the pass; the server checks the signature and expiry without a database or session. When the pass expires, the renewal slip gets you a new one.

---

<!-- nav -->
⬅ [37 Spring Boot – Security, Part 5: JWT Basics](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/37_Security_Part5_JWT_Basics_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [39 Spring Boot – Security, Part 7: OAuth 2.0 vs OIDC and Registering the Client](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/39_Security_Part7_OAuth_and_OIDC_Notes.md) ➡
<!-- nav -->
