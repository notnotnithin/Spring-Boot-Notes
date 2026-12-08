# Spring Boot – HATEOAS RESTful API (Spring Boot #19)

<!-- nav -->
⬅ [18 Spring Boot – Filters vs Interceptors](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/18_Filters_vs_Interceptors_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [20 Spring Boot – ResponseEntity and Response Codes](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/20_Response_Entity_and_Response_Codes_Notes.md) ➡
<!-- nav -->

Source: https://drive.google.com/file/d/1Q2hAaaO3n-xKk6zR2VMf_ob_VGwHB24V/view?usp=drive_link

## 1. What is HATEOAS

**HATEOAS = Hypermedia As The Engine Of Application State.**

It **tells the client what next action it can perform on a particular item.**

Example flow of a user:

![User states and APIs](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/19_HATEOAS_Notes-01.png)

- `POST /adduser` creates an **unverified user.**
- From there: `GET /getuser`, `DELETE /removeuser`, or **verify** the user.
- Verifying can happen by **SMS** (`POST /sms-verify-start`, then `POST /sms-verify-finish`) or by **email** (`POST /email-verify-start`, then `POST /email-verify-finish`).

API response after "Unverified User Added" (`POST /adduser`):

**Without HATEOAS links**

```json
{
    "userID": "123456",
    "name": "SJ",
    "verifyStatus": "UNVERIFIED"
}
```

**With HATEOAS links**

```json
{
    "userID": "123456",
    "name": "SJ",
    "verifyStatus": "UNVERIFIED",
    "links": [
        {
            "rel": "self",
            "href": "http://localhost:8080/api/getUser/123456",
            "type": "GET"
        }
    ]
}
```

Each link says **what** it is (`rel`), **where** to call it (`href`) and **how** (`type` = HTTP method).

## 2. When and why to use HATEOAS links

Two major purposes:

1. **Loose coupling**
2. **API discovery**

The server provides **the next set of APIs (actions) in the response itself,** which the client can take. So the **client has less business logic around the APIs** (which API to invoke, when to invoke, how to invoke, and so on).

### But do not add everything

Adding **all** next possible actions makes the response **bloat up** and has disadvantages:

- Increased **complexity at the server side**
- **Latency** impact
- Increased **payload size**

```json
{
    "userID": "123456",
    "name": "SJ",
    "verifyStatus": "UNVERIFIED",
    "links": [
        { "rel": "self",         "href": "http://localhost:8080/api/getUser/123456",          "type": "GET" },
        { "rel": "remove",       "href": "http://localhost:8080/api/removeuser/123456",       "type": "DELETE" },
        { "rel": "update",       "href": "http://localhost:8080/api/updateuser/123456",       "type": "PATCH" },
        { "rel": "verify-start", "href": "http://localhost:8080/api/sms-verify-start/123456", "type": "POST" },
        { "rel": "verify-finish","href": "http://localhost:8080/api/sms-verify-finish/123456","type": "POST" }
    ]
}
```

> **Never ever add all possible next actions just like that.** A proper analysis needs to be done about what will actually help to achieve **loose coupling.**

### Where is the tight coupling in this example?

It lies in the **verify** process. The client needs some information before it can decide **which verify API to invoke**, so the client has to carry business logic:

```java
if (verifyStatus == "UNVERIFIED") {
    if (verifyType == "SMS") {
        if (verifyState == "NOT_YET_STARTED") {
            // call POST: /sms-verify-start
        } else if (verifyState == "STARTED") {
            // call POST: /sms-verify-finish
        }
    } else if (verifyType == "EMAIL") {
        if (verifyState == "NOT_YET_STARTED") {
            // call POST: /email-verify-start
        } else if (verifyState == "STARTED") {
            // call POST: /email-verify-finish
        }
    }
    ...
}
```

### Removing the dependency with a HATEOAS link

The server runs that logic and returns **only the one link that matters now:**

```json
{
    "userID": "123456",
    "name": "SJ",
    "verifyStatus": "UNVERIFIED",
    "links": [
        {
            "rel": "verify",
            "href": "http://localhost:8080/api/sms-verify-finish/123456",
            "type": "POST"
        }
    ]
}
```

Now **loose coupling is achieved** and the client code looks like:

```java
if (verifyStatus == "UNVERIFIED") {
    // invoke the verify URI given in the HATEOAS link
}
```

If tomorrow email verification replaces SMS, only the server changes: the `href` in the link changes, the client does not.

## 3. Implementation

**Dependency required:**

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-hateoas</artifactId>
    <version>2.6.4</version>
</dependency>
```

(Do not pin the version in a Spring Boot 3 project: leave it out and the Boot parent picks the matching one. Version 2.6.4 is what the video used.)

**Controller:**

```java
@RestController
@RequestMapping(value = "/api/")
public class UserController {

    @Autowired
    User user;

    @PostMapping(path = "/adduser")
    public ResponseEntity<UserResponse> addUser() {

        UserResponse response = user.getUser();

        // our business logic to determine which Verify API needs to be invoked.
        Link verifyLink = WebMvcLinkBuilder.linkTo(UserController.class)
                .slash("sms-verify-finish")
                .slash(response.getUserID())
                .withRel("verify")
                .withType("POST");

        response.addLink(verifyLink);

        return new ResponseEntity<>(response, HttpStatus.OK);
    }
}
```

**Response classes** (a small base class holds the links):

```java
public class HateoasLinks {

    private List<Link> links = new ArrayList<>();

    public void addLink(Link link) {
        links.add(link);
    }
    // getter so Jackson writes "links"
}

public class UserResponse extends HateoasLinks {

    private String userID;
    private String name;
    private String verifyStatus;

    // getters and setters here
}
```

**Other way to create a link** (plain text path, no `WebMvcLinkBuilder`):

```java
Link verifyLink = Link.of("/api/sms-verify-finish/" + response.getUserID())
        .withRel("verify")
        .withType("POST");
```

Spring HATEOAS also ships `RepresentationModel`, `EntityModel` and `CollectionModel`, which already hold the links for you (the video builds its own `HateoasLinks` base class to show the idea).

## 4. Advantages and disadvantages

| Advantages | Disadvantages |
|---|---|
| **Loose coupling:** the client follows links instead of hard coding URLs and rules | Bigger payload |
| **API discovery:** the client learns the next valid actions from the response | More server side logic and complexity |
| Business rules (which action is valid in which state) live in **one place**, the server | Added latency |
| URL changes do not break clients | Clients must know how to read links (extra client effort) |

**In simple words:** a normal API response is a bare answer. A HATEOAS response is an answer with a signpost: "from here you can go to these places". The client follows the signposts and does not need its own map. Put on the signpost only the turns that really matter now.

---

<!-- nav -->
⬅ [18 Spring Boot – Filters vs Interceptors](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/18_Filters_vs_Interceptors_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [20 Spring Boot – ResponseEntity and Response Codes](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/20_Response_Entity_and_Response_Codes_Notes.md) ➡
<!-- nav -->
