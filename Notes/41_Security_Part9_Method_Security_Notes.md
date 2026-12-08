# Spring Boot – Security, Part 9: Role Based Authorization with Annotations (Method Security) (Spring Boot #41)

<!-- nav -->
⬅ [40 Spring Boot – Security, Part 8: OAuth2 Login Implementation, Stateful and Stateless](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/40_Security_Part8_OAuth_Login_Implementation_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [42 Spring Boot – Actuator](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/42_Actuator_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1ip1EDOlGBGJWtD1wGHro1P7OLbnhXIPR/view?usp=drive_link (typed notes), handwritten Security notes https://drive.google.com/file/d/141vCj7skqYhz12hdTGAyYns6Kw1CFCvG/view?usp=drive_link (covering Security Parts 1 to 9). The `@PreAuthorize` / `@PostAuthorize` examples were run on Spring Boot 3.5 and returned the statuses shown.

We have already covered the different types of authentication, and how at the **security filter layer** itself we can do authorization:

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

But in **large scale applications,** where we might have **100s of APIs,** managing the roles in the security filter can become **difficult and cause a scalability issue.** That is where **annotation based role based authorization** comes in: the annotations are used **within our controller (or service) classes,** next to the code they protect.

## 1. Create users with a role and fine grained permissions

(Dynamic users, as seen in [34](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/34_Security_Part2_User_Creation_Notes.md).) A user has **1 role** like `ROLE_ADMIN`, `ROLE_USER`, but can have **many permissions** like `ORDER_READ`, `SALES_DELETE` (more granular):

```java
@Entity
@Table(name = "user_login")
public class UserLoginEntity implements UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(unique = true, nullable = false)
    private String username;

    @Column(nullable = false)
    private String password;

    private String role;              // e.g. "ROLE_USER" or "ROLE_ADMIN"

    @OneToMany(cascade = CascadeType.ALL, fetch = FetchType.EAGER)
    private List<UserPermissionEntity> permissions = new ArrayList<>();

    @Override
    public Collection<? extends GrantedAuthority> getAuthorities() {

        Set<GrantedAuthority> authorities = new HashSet<>();

        authorities.add(new SimpleGrantedAuthority(role));

        permissions.forEach(permission ->
            authorities.add(new SimpleGrantedAuthority(permission.getName()))
        );

        return authorities;
    }

    @Override
    public String getPassword() { return password; }

    @Override
    public String getUsername() { return username; }
}
```

```java
@Entity
@Table(name = "user_permission")
public class UserPermissionEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    // e.g. ORDER_READ, SALES_READ
    private String name;

    // getters and setters
}
```

```java
@RestController
public class UserLoginController {

    @Autowired
    UserLoginEntityService userLoginEntityService;

    @Autowired
    PasswordEncoder passwordEncoder;

    @PostMapping("/user-login")
    public ResponseEntity<String> login(@RequestBody UserLoginEntity userLoginEntity) {

        // hash the password before saving
        userLoginEntity.setPassword(passwordEncoder.encode(userLoginEntity.getPassword()));

        userLoginEntityService.save(userLoginEntity);

        return ResponseEntity.ok("User registered successfully!");
    }
}

@Service
public class UserLoginEntityService implements UserDetailsService {

    @Autowired
    private UserLoginEntityRepository userLoginEntityRepository;

    @Override
    public UserDetails loadUserByUsername(String username) throws UsernameNotFoundException {
        return userLoginEntityRepository.findByUsername(username)
                .orElseThrow(() -> new UsernameNotFoundException("user not found"));
    }

    public UserDetails save(UserLoginEntity userLoginEntity) {
        return userLoginEntityRepository.save(userLoginEntity);
    }
}

@Repository
public interface UserLoginEntityRepository extends JpaRepository<UserLoginEntity, Long> {
    Optional<UserLoginEntity> findByUsername(String username);
}
```

## 2. Enable method security

```java
@Configuration
@EnableWebSecurity
/*
  Without enabling this, @PreAuthorize and @PostAuthorize annotations will be ignored.
*/
@EnableMethodSecurity(prePostEnabled = true)
public class SecurityConfig {

    @Bean
    public PasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder();
    }

    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {

        http.authorizeHttpRequests(auth -> auth
                .requestMatchers("/user-login").permitAll()
                .anyRequest().authenticated()
            )
            .sessionManagement(session -> session
                .sessionCreationPolicy(SessionCreationPolicy.STATELESS)
            )
            .csrf(csrf -> csrf.disable())
            .httpBasic(Customizer.withDefaults());

        return http.build();
    }
}
```

(In Spring Security 6, `@EnableMethodSecurity` already has `prePostEnabled = true` by default.)

## 3. `@PreAuthorize`

Create two controllers, one for ORDER and another for SALES, for testing:

```java
@RestController
@RequestMapping("/api")
public class OrderController {

    @GetMapping("/orders")
    @PreAuthorize("hasRole('USER') and hasAuthority('ORDER_READ')")
    public ResponseEntity<String> readOrders() {
        return ResponseEntity.ok("ALL orders has been fetched successfully");
    }
}

@RestController
@RequestMapping("/api")
public class SalesController {

    @GetMapping("/sales")
    @PreAuthorize("hasAuthority('SALES_READ')")
    public ResponseEntity<String> readSalesDetails() {
        return ResponseEntity.ok("ALL Sales details has been fetched successfully");
    }
}
```

Above we created a user who has both `ROLE_USER` and `ORDER_READ`, so the `/orders` API is **successfully executed.** When we try `/sales`, which the user has no permission for, the request **throws an exception** (an `AccessDeniedException` which becomes **403**). (Verified: `200` for `/orders`, `403` for `/sales`, and `403` on `/orders` for a user with the role but without `ORDER_READ`.)

### `hasRole` vs `hasAuthority`

Spring Boot treats **`hasRole` and `hasAuthority` in a similar way;** the only difference is:

- For **`hasRole`, `ROLE_` is appended** to the name (`hasRole('USER')` checks for the authority `ROLE_USER`).

```java
// SecurityExpressionRoot.java (framework)
@Override
public final boolean hasAuthority(String authority) {
    return hasAnyAuthority(authority);
}

@Override
public final boolean hasAnyAuthority(String... authorities) {
    return hasAnyAuthorityName(null, authorities);
}

@Override
public final boolean hasRole(String role) {
    return hasAnyRole(role);
}

@Override
public final boolean hasAnyRole(String... roles) {
    return hasAnyAuthorityName(this.defaultRolePrefix, roles);
}

private boolean hasAnyAuthorityName(String prefix, String... roles) {
    Set<String> roleSet = getAuthoritySet();
    for (String role : roles) {
        String defaultedRole = getRoleWithDefaultPrefix(prefix, role);
        if (roleSet.contains(defaultedRole)) {
            return true;
        }
    }
    return false;
}
```

So both only look into the user's **set of `GrantedAuthority` strings;** a role is simply an authority with the `ROLE_` prefix.

## 4. How does it run before the controller method?

**Because of interceptors.** The **`@PreAuthorize`** annotation is intercepted by **`AuthorizationManagerBeforeMethodInterceptor`** (it is AOP, see [11 AOP](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/11_AOP_Notes.md); what interceptors are and how they differ from filters is in [17](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/17_Custom_Interceptors_Notes.md) and [18](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/18_Filters_vs_Interceptors_Notes.md)).

![Method security flow](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/41_Security_Part9_Method_Security_Notes-01.png)

The string inside is an expression in **SpEL (Spring Expression Language).** The Spring framework has the `SpelExpressionParser` class which helps in parsing and compiling these strings; the expression is evaluated against the current `Authentication` (and the method arguments) and must give `true`:

```
"hasRole('USER') and hasAuthority('ORDER_READ')"   ->   parse (SpelExpressionParser)   ->   evaluate with the Authentication   ->   true / false
```

### More logical operators

| Operator | Description | Example |
|---|---|---|
| `and` | logical AND | `hasRole('ADMIN') and hasAuthority('READ')` |
| `or` | logical OR | `hasRole('ADMIN') or hasRole('USER')` |
| `not` | logical NOT | `not hasRole('ADMIN')` |
| `!` | also logical NOT | `!hasAuthority('DELETE')` |

### Relational operators

| Operator | Description | Example |
|---|---|---|
| `==` | equal | `#value == 15` |
| `!=` | not equal | `#value != 15` |
| `<` | less than | `#value < 100` |
| `>` | greater than | `#value > 100` |
| `<=` | less than or equal | `#value <= 15` |
| `>=` | greater than or equal | `#value >= 90` |

**Using the method arguments and the logged in user:** `#id` refers to the method parameter named `id`; `authentication.principal` is the logged in user:

```java
@PreAuthorize("#id == authentication.principal.id")
@GetMapping("/users/{id}")
public User fetchUserDetails(@PathVariable Long id) {
    return userServiceObject.fetchUserDetails(id);
}
```

So a user may fetch **only their own** details. (Verified with a variant: `#name == authentication.principal.username` returned `200` for the own name and `403` for someone else's.) This needs the principal class (your `UserDetails` implementation) to have an `id` property, and the compiler to keep parameter names (Spring Boot's Maven parent enables `-parameters`).

## 5. `@PostAuthorize`

It does the authorization **after the execution of the API, but before sending the response back to the user.** It is intercepted by **`AuthorizationManagerAfterMethodInterceptor`.** It can look at the **returned object** with `returnObject`: useful when we can know who owns the data only after loading it.

```java
@RestController
@RequestMapping("/api")
public class OrderController {

    @GetMapping("/orders")
    @PreAuthorize("hasRole('USER') and hasAuthority('ORDER_READ')")
    @PostAuthorize("returnObject.userID == authentication.principal.id")
    public OrderDTO readOrders() {

        OrderDTO orderDTO = new OrderDTO();
        /*
          For testing purposes, I have hardcoded the user ID,
          and added the userID of "a_user"
        */
        orderDTO.userID = 11;       // hardcoding for now
        orderDTO.orderID = 100001;

        return orderDTO;
    }
}
```

Two users were created: calling the API with **`b_user`'s** credentials fails (the returned order belongs to user 11, `a_user`), calling with **`a_user`'s** credentials succeeds. (Verified: a mismatch gave `403` and a match `200` with the body.)

**Important:** the method **has already run** when `@PostAuthorize` is evaluated, so any side effect (a DB write) has already happened. Use it for **reads;** use `@PreAuthorize` to stop an action before it starts.

## 6. Other method security annotations

| Annotation | Use |
|---|---|
| `@PreAuthorize("...")` | check **before** the method (most common) |
| `@PostAuthorize("...")` | check **after** the method, can use `returnObject` |
| `@PreFilter` / `@PostFilter` | filter a collection argument / return value element by element |
| `@Secured("ROLE_ADMIN")` | simple role check, no SpEL (needs `securedEnabled = true`) |
| `@RolesAllowed("ADMIN")` | the JSR-250 version (needs `jsr250Enabled = true`) |

## 7. Filter level vs method level authorization

| | `authorizeHttpRequests` (filter) | `@PreAuthorize` (method) |
|---|---|---|
| Where | one central security config | next to each controller or service method |
| Matches on | URL patterns and HTTP methods | the method, its arguments and its result |
| Good for | coarse rules (`/admin/**` needs ADMIN) | fine grained rules (own data only, permissions) |
| Large applications | one big list to maintain | rules stay close to the code |
| Works below the web layer | no | **yes** (any Spring bean method) |

They combine well: coarse URL rules in the filter chain, fine grained rules by annotation.

**In simple words:** instead of keeping one giant list of "who may open which URL" in one file, you stick a small lock on each method: "only USER with ORDER_READ" (checked before), or "only the owner of this order" (checked after, once we know whose order it is).

---

<!-- nav -->
⬅ [40 Spring Boot – Security, Part 8: OAuth2 Login Implementation, Stateful and Stateless](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/40_Security_Part8_OAuth_Login_Implementation_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [42 Spring Boot – Actuator](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/42_Actuator_Notes.md) ➡
<!-- nav -->
