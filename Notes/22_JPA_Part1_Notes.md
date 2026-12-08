# Spring Boot – JPA, Part 1: JDBC and JdbcTemplate (Spring Boot #22)

<!-- nav -->
⬅ [21 Spring Boot – Exception Handling](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/21_Exception_Handling_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [23 Spring Boot – JPA, Part 2: Setup and JPA Architecture](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/23_JPA_Part2_Setup_and_Architecture_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1z_wfjk6BFfHXl7pUVXlmTpJXBO-1mbqm/view?usp=drive_link (typed notes), handwritten version https://drive.google.com/file/d/19wKUSN1C1pLDMxDLPiP7NR3NQMmylmFP/view?usp=drive_link. The `JdbcTemplate` examples were run on H2 and gave the results shown.

Before JPA, let us recall **JDBC.**

## 1. JDBC (Java Database Connectivity)

JDBC provides an **interface** to:

- make a **connection** with the DB
- **query** the DB
- **process the result**

![JDBC layers](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/22_JPA_Part1_Notes-01.png)

The **actual implementation** is provided by the **specific DB drivers:**

| DB | Driver | Class |
|---|---|---|
| MySQL | Connector/J | `com.mysql.cj.jdbc.Driver` |
| PostgreSQL | PostgreSQL JDBC Driver | `org.postgresql.Driver` |
| H2 (in-memory) | H2 Database Engine | `org.h2.Driver` |

### Using JDBC without Spring Boot

```java
public class DatabaseConnection {

    public Connection getConnection() {
        try {
            // H2 driver loading
            Class.forName("org.h2.Driver");

            // establish connection with DB
            return DriverManager.getConnection("jdbc:h2:mem:userDB", "sa", "");
        } catch (ClassNotFoundException | SQLException e) {
            // handle exception
        }
        return null;
    }
}
```

```java
public class UserDAO {

    public void createUserTable() {
        try {
            Connection connection = new DatabaseConnection().getConnection();
            Statement statementQuery = connection.createStatement();
            String sql = "CREATE TABLE users(user_id INT AUTO_INCREMENT PRIMARY KEY, "
                       + "user_name VARCHAR(100), age INT)";
            statementQuery.executeUpdate(sql);
        } catch (SQLException e) { /** handle exception **/ }
        finally { /** close statementQuery and connection **/ }
    }

    public void createUser(String userName, int userAge) {
        try {
            Connection connection = new DatabaseConnection().getConnection();
            String sqlQuery = "INSERT INTO users(user_name, age) VALUES (?, ?)";
            PreparedStatement preparedQuery = connection.prepareStatement(sqlQuery);
            preparedQuery.setString(1, userName);
            preparedQuery.setInt(2, userAge);
            preparedQuery.executeUpdate();
        } catch (SQLException e) { /** handle exception **/ }
        finally { /** close preparedQuery and connection **/ }
    }

    public void readUsers() {
        try {
            Connection connection = new DatabaseConnection().getConnection();
            String sqlQuery = "SELECT * FROM users";
            PreparedStatement preparedQuery = connection.prepareStatement(sqlQuery);
            ResultSet output = preparedQuery.executeQuery();
            while (output.next()) {
                String userDetails = output.getInt("user_id") + ":"
                                   + output.getString("user_name") + ":"
                                   + output.getInt("age");
                System.out.println(userDetails);
            }
        } catch (SQLException e) { /** handle exception **/ }
        finally { /** close preparedQuery and connection **/ }
    }
}
```

`Connection`, `Statement`, `PreparedStatement`, `ResultSet` are all **interfaces provided by JDBC** and each driver provides the implementation.

But there is so much **boilerplate code:**

- **Driver class loading**
- **DB connection making**
- **Exception handling**
- **Closing** of the DB connection and other objects like `Statement`, etc.
- **Manual handling of the DB connection pool**

## 2. JDBC with Spring Boot: `JdbcTemplate`

![Boilerplate removed](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/22_JPA_Part1_Notes-02.png)

`pom.xml`:

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-jdbc</artifactId>
</dependency>

<dependency>
    <groupId>com.h2database</groupId>
    <artifactId>h2</artifactId>
    <scope>runtime</scope>
</dependency>
```

Spring provides the **`JdbcTemplate`** class which **removes all the boilerplate code.**

```java
@Component
public class UserService {

    @Autowired
    UserRepository userRepository;

    public void createTable() {
        userRepository.createTable();
    }

    public void insertUser(String userName, int age) {
        userRepository.insertUser(userName, age);
    }

    public List<User> getUsers() {
        List<User> users = userRepository.getUsers();
        for (User user : users) {
            System.out.println(user.userId + ":" + user.getUserName() + ":" + user.getAge());
        }
        return users;
    }
}
```

```java
@Repository
public class UserRepository {

    @Autowired
    JdbcTemplate jdbcTemplate;

    public void createTable() {
        jdbcTemplate.execute(
            "CREATE TABLE users (user_id INT AUTO_INCREMENT PRIMARY KEY, " +
            "user_name VARCHAR(100), age INT)"
        );
    }

    public void insertUser(String name, int age) {
        String insertQuery = "INSERT INTO users (user_name, age) VALUES (?, ?)";
        jdbcTemplate.update(insertQuery, name, age);
    }

    public List<User> getUsers() {
        String selectQuery = "SELECT * FROM users";
        return jdbcTemplate.query(selectQuery, (rs, rowNum) -> {
            User user = new User();
            user.setUserId(rs.getInt("user_id"));
            user.setUserName(rs.getString("user_name"));
            user.setAge(rs.getInt("age"));
            return user;
        });
    }
}
```

```properties
# application.properties
spring.datasource.url=jdbc:h2:mem:userDB
spring.datasource.driver-class-name=org.h2.Driver
spring.datasource.username=sa
spring.datasource.password=
spring.h2.console.enabled=true
```

```java
public class User {

    int userId;
    String userName;
    int age;

    // getters and setters
}
```

### What `JdbcTemplate` takes care of

| Boilerplate | How `JdbcTemplate` handles it |
|---|---|
| **Driver class loading** | loaded at application startup in the `DriverManager` class |
| **DB connection making** | `JdbcTemplate` takes care of it whenever we execute any query |
| **Exception handling** | plain JDBC gives one generic `SQLException`; `JdbcTemplate` gives **granular** exceptions like `DuplicateKeyException`, `QueryTimeoutException`, etc. (defined in the `org.springframework.dao` package; they are all `DataAccessException` subclasses, unchecked) |
| **Closing the connection and other resources** | on success or failure of `update` / `query`, it closes the resources or **returns the connection to the pool** itself |
| **Manual connection pool handling** | Spring Boot provides a default pool, **HikariCP** |

### The connection pool: HikariCP

Spring Boot provides **HikariCP** as the default JDBC connection pool. (The video quotes a default size of 10; Hikari's `maximumPoolSize` default is 10 and `minimumIdle` defaults to the same as the maximum.) We can change the configuration in `application.properties`:

```properties
spring.datasource.hikari.maximum-pool-size=10
spring.datasource.hikari.minimum-idle=5
```

We can also configure a **different pool** or a custom data source bean:

```java
@Configuration
public class AppConfig {

    @Bean
    public DataSource dataSource() {
        HikariDataSource dataSource = new HikariDataSource();
        dataSource.setDriverClassName("org.h2.Driver");
        dataSource.setJdbcUrl("jdbc:h2:mem:userDB");
        dataSource.setUsername("sa");
        dataSource.setPassword("");
        return dataSource;
    }
}
```

**In simple words:** opening a connection to a DB is like opening a phone line, and plain JDBC makes you dial, talk, hang up and handle every error by hand. A connection pool keeps a few lines open and ready, and `JdbcTemplate` borrows one, runs your SQL, and puts it back.

## 3. `JdbcTemplate` frequently used methods

| Method | Use for | Sample |
|---|---|---|
| `update(String sql, Object... args)` | insert, update, delete | see below |
| `update(String sql, PreparedStatementSetter pss)` | insert, update, delete with full control of the statement | see below |
| `query(String sql, RowMapper<T> rowMapper)` | get **multiple rows** | see below |
| `queryForList(String sql, Class<T> elementType)` | get a **single column of multiple rows** | see below |
| `queryForObject(String sql, Object[] args, Class<T> requiredType)` | get a **single row** | see below |
| `queryForObject(String sql, Class<T> requiredType)` | get a **single value** | see below |

### `update(sql, args...)`

```java
String insertQuery = "INSERT INTO users (user_name, age) VALUES (?, ?)";
int rowsAffected = jdbcTemplate.update(insertQuery, "X", 27);

String updateQuery = "UPDATE users SET age = ? WHERE user_id = ?";
int rowsAffected = jdbcTemplate.update(updateQuery, 29, 1);

String deleteQuery = "DELETE FROM users WHERE user_id = ?";
int rowsAffected = jdbcTemplate.update(deleteQuery, 1);
```

It returns the number of rows affected (verified: `1`).

### `update(sql, PreparedStatementSetter)`

```java
String insertQuery = "INSERT INTO users (user_name, age) VALUES (?, ?)";
jdbcTemplate.update(insertQuery, (PreparedStatement ps) -> {
    ps.setString(1, "X");
    ps.setInt(2, 25);
});

String updateQuery = "UPDATE users SET age = ? WHERE user_id = ?";
jdbcTemplate.update(updateQuery, (PreparedStatement ps) -> {
    ps.setInt(1, 29);          // the video's snippet wrote ps.setString(1, 29), which does not compile
    ps.setInt(2, 1);
});

String deleteQuery = "DELETE FROM users WHERE user_id = ?";
jdbcTemplate.update(deleteQuery, (PreparedStatement ps) -> {
    ps.setInt(1, 2);
});
```

### `query(sql, RowMapper)`: multiple rows

```java
List<User> users = jdbcTemplate.query("SELECT * FROM users", (rs, rowNum) -> {
    User user = new User();
    user.setUserId(rs.getInt("user_id"));
    user.setUserName(rs.getString("user_name"));
    user.setAge(rs.getInt("age"));
    return user;
});
```

The `RowMapper` is called once per row and turns it into an object.

### `queryForList(sql, elementType)`: single column, multiple rows

```java
List<String> userNames = jdbcTemplate.queryForList("SELECT user_name FROM users", String.class);
```

### `queryForObject`: single row

```java
User user = jdbcTemplate.queryForObject(
        "SELECT * FROM users WHERE user_id = ?",
        new BeanPropertyRowMapper<>(User.class),     // maps columns to the User bean properties
        1);
```

The video's version, `queryForObject("SELECT * FROM users WHERE user_id = ?", new Object[]{1}, User.class)`, does **not** work for a bean: the `Class` argument is only for **single column** results like `String` or `Integer` (verified: it throws `IncorrectResultSetColumnCountException`). Use a `RowMapper` (a lambda or `BeanPropertyRowMapper`) for a row. `BeanPropertyRowMapper` maps `user_name` to `userName` automatically.

If no row is found, `queryForObject` throws `EmptyResultDataAccessException` (verified).

### `queryForObject(sql, requiredType)`: single value

```java
int userCount = jdbcTemplate.queryForObject("SELECT COUNT(*) FROM users", Integer.class);
```

## 4. Limits of `JdbcTemplate` (why JPA comes next)

You still write **SQL by hand**, **map every column** to a field yourself, and the SQL is tied to one database. JPA and Hibernate (next parts) remove that by mapping **objects to tables** and generating the SQL.

---

<!-- nav -->
⬅ [21 Spring Boot – Exception Handling](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/21_Exception_Handling_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [23 Spring Boot – JPA, Part 2: Setup and JPA Architecture](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/23_JPA_Part2_Setup_and_Architecture_Notes.md) ➡
<!-- nav -->
