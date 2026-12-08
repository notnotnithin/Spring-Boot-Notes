# Spring Boot – Security, Part 2: User Creation and Password Encoding (Spring Boot #34)

<!-- nav -->
⬅ [33 Spring Boot – Security, Part 1: Setup and Architecture](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/33_Security_Part1_Setup_and_Architecture_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [35 Spring Boot – Security, Part 3: Form Based Authentication and Role Based Access](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/35_Security_Part3_Form_Based_Authentication_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1HKMoc-gPt8Sv05ePDcJmRg_XXA2_h1Ua/view?usp=drive_link (the single Drive file titled "Security Part 2 and Part 3"; this note covers its user creation half, [35 Form Based Authentication](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/35_Security_Part3_Form_Based_Authentication_Notes.md) covers the rest), plus the handwritten Security notes https://drive.google.com/file/d/141vCj7skqYhz12hdTGAyYns6Kw1CFCvG/view?usp=drive_link (covering Security Parts 1 to 9). The default user, `{noop}` / `{bcrypt}` encoders and the login behaviour were verified by running Spring Boot 3.5.

Before we proceed with the authentication and authorization methods, we first need to see the **user creation process,** because that is the first step: authentication and authorization happen only **after a user exists.**

## 1. What happens when we just add the dependency

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-security</artifactId>
</dependency>
```

Start the server and look at the log:

```
Using generated security password: 65341001-1e0d-4bad-9440-0f8b1c51cfa9

This generated password is for development use only. Your security configuration must be updated before running your application in production.
```

During server startup a user is **created automatically** with the default username **`user`** and a **random password** (a UUID) generated for testing. **Each time the server is restarted a new random password is generated.** (The handwritten notes call this out as: "Global AuthenticationManager configured with a `UserDetailsService` bean with name `inMemoryUserDetailsManager`".)

```java
// SecurityProperties.java (framework)
public static class User {

    /** Default user name */
    private String name = "user";

    /** Password for the default username */
    private String password = UUID.randomUUID().toString();

    /** Granted roles for the default username */
    private List<String> roles = new ArrayList<>();

    private boolean passwordGenerated = true;
    // getters and setters
}
```

```java
// UserDetailsServiceAutoConfiguration.java (framework)
@Bean
public InMemoryUserDetailsManager inMemoryUserDetailsManager(
        SecurityProperties properties,
        ObjectProvider<PasswordEncoder> passwordEncoder) {

    SecurityProperties.User user = properties.getUser();
    List<String> roles = user.getRoles();

    return new InMemoryUserDetailsManager(
        User.withUsername(user.getName())
            .password(getOrDeducePassword(user, passwordEncoder.getIfAvailable()))
            .roles(StringUtils.toStringArray(roles))
            .build()
    );
}
```

```java
// InMemoryUserDetailsManager.java (framework)
private final Map<String, MutableUserDetails> users = new HashMap<>();

public InMemoryUserDetailsManager(UserDetails... users) {
    for (UserDetails user : users) {
        createUser(user);
    }
}

@Override
public void createUser(UserDetails user) {
    Assert.isTrue(!userExists(user.getUsername()), "user should not exist");
    this.users.put(user.getUsername().toLowerCase(), new MutableUser(user));
}
```

So the user lives in a `HashMap` inside the `InMemoryUserDetailsManager` bean.

![User creation options](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/34_Security_Part2_User_Creation_Notes-01.png)

**How can we control the user creation logic?** Three ways.

## 2. 1st way: `application.properties` (only for development and testing)

```properties
spring.security.user.name=my_username
spring.security.user.password=my_password
spring.security.user.roles=ADMIN
```

Internally Spring uses reflection and calls `setName()` and `setPassword()` of `SecurityProperties.User` and overrides the default values. Now, during application startup, **no default username and generated password are created.**

## 3. 2nd way: a custom `InMemoryUserDetailsManager` bean (only for development and testing)

```java
@Configuration
@EnableWebSecurity
public class SecurityConfig {

    @Bean
    public UserDetailsService userDetailsService() {

        UserDetails user1 = User.withUsername("my_username_1")
                .password("{noop}my_password_1")       // {noop} means no encoding or hashing
                .roles("ADMIN")
                .build();

        UserDetails user2 = User.withUsername("my_username_2")
                .password("{noop}1234")                // {noop} means no encoding or hashing
                .roles("USER")
                .build();

        return new InMemoryUserDetailsManager(user1, user2);
    }
}
```

### Why do we append `{noop}`?

The **default format for storing a password** is **`{id}encodedpassword`.** The `{id}` can be `{noop}`, `{bcrypt}`, `{sha256}` and so on. It tells the **`DelegatingPasswordEncoder`** (the default `PasswordEncoder`) which algorithm was used.

- To store the password **without any encoding or hashing:** store `{noop}plain_password`.

During authentication:

1. First it **fetches the user's password** from the in-memory store.
2. Then it goes for the **comparing logic:** stored password vs the password provided for authentication.
3. It **takes out the `{noop}` or `{bcrypt}`** prefix from the stored password.
4. If it is `{noop}`, it directly compares the remaining stored password and the provided password.
5. If it is `{bcrypt}`, it **hashes the provided password** using `BCryptPasswordEncoder` and matches it against the remaining stored password.

To store a **hashed password** (hashed with the bcrypt algorithm):

```java
@Bean
public UserDetailsService userDetailsService() {

    UserDetails user1 = User.withUsername("my_username_1")
            .password("{bcrypt}" + new BCryptPasswordEncoder().encode("my_password_1"))
            .roles("ADMIN")
            .build();

    return new InMemoryUserDetailsManager(user1);
}
```

In memory the password is stored as `{bcrypt}hashed_password`, and during authentication we provide `my_password_1`, and we are **still able to authenticate** because of the `DelegatingPasswordEncoder`: it first checks the format of the stored password (`{bcrypt}`), passes the incoming password to `BCryptPasswordEncoder`, and after hashing does the matching.

### Without the `{id}` prefix: define the `PasswordEncoder` bean

If we do not want `{bcrypt}` or another `{id}` in front of the password, we define **which `PasswordEncoder` to use.** Since we always use 1 algorithm, the control does not go to the `DelegatingPasswordEncoder`; it goes directly to the specific encoder, so **there is no need to put the `{id}`:**

```java
@Configuration
@EnableWebSecurity
public class SecurityConfig {

    @Bean
    public PasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder();
    }

    @Bean
    public UserDetailsService userDetailsService() {

        UserDetails user1 = User.withUsername("my_username_1")
                .password(new BCryptPasswordEncoder().encode("my_password_1"))
                .roles("ADMIN")
                .build();

        return new InMemoryUserDetailsManager(user1);
    }
}
```

(Verified both ways. With the `BCryptPasswordEncoder` bean present, a user stored as `{noop}pw` **fails to log in,** because the bean replaces the delegating encoder and `{noop}` is no longer understood. Pick one style and keep it.)

## 4. 3rd way: usernames and hashed passwords in the DB (recommended for production)

```java
@Entity
@Table(name = "user_auth")
/*
  Implements UserDetails because, during authentication (form, basic, jwt etc.),
  the security framework tries to fetch the user and return an object of UserDetails only.
  If we do not implement it, then we have to do the mapping (from UserAuthEntity to UserDetails).
*/
public class UserAuthEntity implements UserDetails {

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

    @Override public boolean isAccountNonExpired()     { return true; }
    @Override public boolean isAccountNonLocked()      { return true; }
    @Override public boolean isCredentialsNonExpired() { return true; }
    @Override public boolean isEnabled()               { return true; }

    @Override public String getPassword() { return password; }
    @Override public String getUsername() { return username; }

    public void setPassword(String password) { this.password = password; }
    public String getRole() { return role; }
    public void setRole(String role) { this.role = role; }
    // other getters and setters
}
```

```java
@Repository
public interface UserAuthEntityRepository extends JpaRepository<UserAuthEntity, Long> {

    Optional<UserAuthEntity> findByUsername(String username);
}
```

```java
@Service
/*
  Implements UserDetailsService because, for the same reason, during authentication, based on
  the authentication method we are using (basic, jwt, form etc.) it will try to load the user first.
  But since we are using the DB for storing the username and password, Spring Security does not
  know how to fetch it, so we have to implement UserDetailsService and override loadUserByUsername.
*/
public class UserAuthEntityService implements UserDetailsService {

    @Autowired
    private UserAuthEntityRepository userAuthEntityRepository;

    public UserDetails save(UserAuthEntity userAuth) {
        return userAuthEntityRepository.save(userAuth);
    }

    @Override
    public UserAuthEntity loadUserByUsername(String username) throws UsernameNotFoundException {

        return userAuthEntityRepository.findByUsername(username)
                .orElseThrow(() -> new UsernameNotFoundException("User not found"));
    }
}
```

```java
@RestController
@RequestMapping("/auth")
public class UserAuthController {

    @Autowired
    private UserAuthEntityService userAuthEntityService;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @PostMapping("/register")
    public ResponseEntity<String> register(@RequestBody UserAuthEntity userAuthDetails) {

        // Hash the password before saving
        userAuthDetails.setPassword(
            passwordEncoder.encode(userAuthDetails.getPassword())
        );

        // Save the user
        userAuthEntityService.save(userAuthDetails);

        return ResponseEntity.ok("User registered successfully!");
    }
}
```

**Never store plain passwords:** hash them with a slow, salted algorithm (bcrypt) **before** saving; the `PasswordEncoder` is used twice, once at registration (`encode`) and every time at login (`matches`).

### Opening the registration API

By default in Spring Boot Security **all endpoints are AUTHENTICATED:** we have to authenticate ourselves (username/password, JWT, ...) to access any API. So how do we access `/auth/register`, which is just the first step to create a user? **We relax the authentication for this API,** which is the industry standard:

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

        http
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/auth/register").permitAll()
                .anyRequest().authenticated()
            )
            .csrf(csrf -> csrf.disable())
            .httpBasic(Customizer.withDefaults());

        return http.build();
    }
}
```

(`csrf.disable()` is fine here because the example uses stateless HTTP Basic; for session based form login keep CSRF on, [35](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/35_Security_Part3_Form_Based_Authentication_Notes.md).)

## 5. Summary

| Way | Where users live | Use |
|---|---|---|
| default | one `user`, random password per start | nothing real, just to see it work |
| `spring.security.user.*` | properties file | development and tests |
| `InMemoryUserDetailsManager` bean | memory | development and tests |
| `UserDetails` entity + `UserDetailsService` + `PasswordEncoder` | **database** | **production** |

**In simple words:** Spring Security needs a register of users. Out of the box it makes one fake user for you. For real work you keep users in your DB, store only the hashed password, and teach Spring how to look a user up by name (`UserDetailsService`).

---

<!-- nav -->
⬅ [33 Spring Boot – Security, Part 1: Setup and Architecture](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/33_Security_Part1_Setup_and_Architecture_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [35 Spring Boot – Security, Part 3: Form Based Authentication and Role Based Access](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/35_Security_Part3_Form_Based_Authentication_Notes.md) ➡
<!-- nav -->
