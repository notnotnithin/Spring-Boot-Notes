# Spring Boot Notes

Detailed study notes on Spring Boot, from the basics of Servlets and Spring MVC through dependency injection, transactions, JPA and Spring Security. There are 43 topics, each in its own Markdown file with diagrams.

The notes keep the original numbering of the series, so read them in order if you are new to Spring Boot. Each file has navigation links to the previous and next topic.

## How to use this repository

- Start from the [full index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md), or pick a section below.
- All notes are in [`Notes/`](https://github.com/notnotnithin/Spring-Boot-Notes/tree/main/Notes), and the diagrams they use are in [`Notes/diagrams/`](https://github.com/notnotnithin/Spring-Boot-Notes/tree/main/Notes/diagrams).
- The notes are plain Markdown. They render on GitHub, or in any Markdown viewer that shows images.

## Contents

### Fundamentals (01–04)

| # | Topic |
|---|---|
| 01 | [Introduction: Servlets, Spring, Spring MVC and Spring Boot](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/01_Introduction_Notes.md) |
| 02 | [Project Setup and Layered Architecture](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/02_Setup_and_Layered_Architecture_Notes.md) |
| 03 | [Maven and its Lifecycle](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/03_Maven_and_its_Lifecycle_Notes.md) |
| 04 | [Web Annotations](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/04_Annotations_Notes.md) |

### Beans, Dependency Injection and Configuration (05–11)

| # | Topic |
|---|---|
| 05 | [Bean and its Lifecycle](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/05_Bean_and_its_Lifecycle_Notes.md) |
| 06 | [Dependency Injection](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/06_Dependency_Injection_Notes.md) |
| 07 | [Bean Scope](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/07_Bean_Scope_Notes.md) |
| 08 | [Dynamic Initialized Beans](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/08_Dynamic_initialized_Beans_Notes.md) |
| 09 | [@ConditionalOnProperty](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/09_ConditionalOnProperty_Notes.md) |
| 10 | [Profiles](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/10_Profile_Notes.md) |
| 11 | [AOP (Aspect Oriented Programming)](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/11_AOP_Notes.md) |

### Transactions and Async (12–16)

| # | Topic |
|---|---|
| 12 | [@Transactional, Part 1: Why Transactions and How @Transactional Works](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/12_Transactional_Part1_Notes.md) |
| 13 | [@Transactional, Part 2: Transaction Managers and Propagation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/13_Transactional_Part2_Notes.md) |
| 14 | [@Transactional, Part 3: Isolation Levels and Locking](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/14_Transactional_Part3_Notes.md) |
| 15 | [@Async, Part 1: Thread Pools and Executors](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/15_Async_Annotation_Part1_Notes.md) |
| 16 | [@Async, Part 2: Conditions, Transactions, Return Types and Exceptions](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/16_Async_Annotation_Part2_Notes.md) |

### Web Layer and REST (17–21)

| # | Topic |
|---|---|
| 17 | [Custom Interceptors and Custom Annotations](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/17_Custom_Interceptors_Notes.md) |
| 18 | [Filters vs Interceptors](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/18_Filters_vs_Interceptors_Notes.md) |
| 19 | [HATEOAS RESTful API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/19_HATEOAS_Notes.md) |
| 20 | [ResponseEntity and Response Codes](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/20_Response_Entity_and_Response_Codes_Notes.md) |
| 21 | [Exception Handling](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/21_Exception_Handling_Notes.md) |

### Data Access with JPA (22–31)

| # | Topic |
|---|---|
| 22 | [JPA, Part 1: JDBC and JdbcTemplate](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/22_JPA_Part1_Notes.md) |
| 23 | [JPA, Part 2: Setup and JPA Architecture](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/23_JPA_Part2_Setup_and_Architecture_Notes.md) |
| 24 | [JPA, Part 3: First Level Cache](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/24_JPA_Part3_First_Level_Cache_Notes.md) |
| 25 | [JPA, Part 4: Second Level Cache](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/25_JPA_Part4_Second_Level_Cache_Notes.md) |
| 26 | [JPA, Part 5: Mapping Classes to Tables (DTO to Table)](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/26_JPA_Part5_DTO_to_Table_Notes.md) |
| 27 | [JPA, Part 6: Association Types, One-to-One, Cascade and Fetch](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/27_JPA_Part6_One_to_One_Notes.md) |
| 28 | [JPA, Part 7: One-to-Many, Many-to-One and Many-to-Many](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/28_JPA_Part7_One_to_Many_Notes.md) |
| 29 | [JPA, Part 8: Derived Queries, JPQL, N+1 Problem](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/29_JPA_Part8_Derived_and_JPQL_Notes.md) |
| 30 | [JPA, Part 9: Native Queries and the Criteria API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/30_JPA_Part9_Native_and_Criteria_API_Notes.md) |
| 31 | [JPA, Part 10: Specification API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/31_JPA_Part10_Specification_API_Notes.md) |

### Security (32–41)

| # | Topic |
|---|---|
| 32 | [Common Web Attacks: CSRF, XSS, CORS, SQL Injection](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/32_Attacks_Notes.md) |
| 33 | [Security, Part 1: Setup and Architecture](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/33_Security_Part1_Setup_and_Architecture_Notes.md) |
| 34 | [Security, Part 2: User Creation and Password Encoding](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/34_Security_Part2_User_Creation_Notes.md) |
| 35 | [Security, Part 3: Form Based Authentication and Role Based Access](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/35_Security_Part3_Form_Based_Authentication_Notes.md) |
| 36 | [Security, Part 4: Basic Authentication](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/36_Security_Part4_Basic_Authentication_Notes.md) |
| 37 | [Security, Part 5: JWT Basics](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/37_Security_Part5_JWT_Basics_Notes.md) |
| 38 | [Security, Part 6: JWT Authentication Implementation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/38_Security_Part6_JWT_Implementation_Notes.md) |
| 39 | [Security, Part 7: OAuth 2.0 vs OIDC and Registering the Client](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/39_Security_Part7_OAuth_and_OIDC_Notes.md) |
| 40 | [Security, Part 8: OAuth2 Login Implementation, Stateful and Stateless](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/40_Security_Part8_OAuth_Login_Implementation_Notes.md) |
| 41 | [Security, Part 9: Role Based Authorization with Annotations (Method Security)](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/41_Security_Part9_Method_Security_Notes.md) |

### Production Readiness and Configuration (42–43)

| # | Topic |
|---|---|
| 42 | [Actuator](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/42_Actuator_Notes.md) |
| 43 | [@ConfigurationProperties](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/43_ConfigurationProperties_Notes.md) |

## Repository layout

```
.
├── README.md
└── Notes/
    ├── 00_Spring_Boot_Index.md   # full index of all topics
    ├── 01_…_Notes.md … 43_…_Notes.md
    └── diagrams/                 # PNG diagrams referenced by the notes
```
