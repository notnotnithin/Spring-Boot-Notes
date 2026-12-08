# Spring Boot – ResponseEntity and Response Codes (Spring Boot #20)

<!-- nav -->
⬅ [19 Spring Boot – HATEOAS RESTful API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/19_HATEOAS_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [21 Spring Boot – Exception Handling](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/21_Exception_Handling_Notes.md) ➡
<!-- nav -->

Source: https://drive.google.com/file/d/14R3BOVfHs2rP9wyPKVAk9WcEaksVZnI5/view?usp=drive_link

## 1. Parts of a response

![HTTP code families](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/20_Response_Entity_and_Response_Codes_Notes-01.png)

A response generally contains **3 parts:**

| Part | Meaning |
|---|---|
| **Status code** | the HTTP return code like `200 OK`, `500 INTERNAL_SERVER_ERROR` |
| **Header** | additional information (optional) |
| **Body** | the data to be sent in the response |

We use **`ResponseEntity<T>`** to create the response, where `T` is the **type of the body.**

```java
@GetMapping(path = "/get-user")
public ResponseEntity<String> getUser() {
    return ResponseEntity.ok("My Response Body Object can go here");
}
```

or with headers and an explicit status:

```java
@GetMapping(path = "/get-user")
public ResponseEntity<String> getUser() {

    HttpHeaders headers = new HttpHeaders();
    headers.add("My-Header1", "SomeValue1");
    headers.add("My-Header2", "SomeValue2");

    return ResponseEntity.status(HttpStatus.OK)
            .headers(headers)
            .body("My Response Body Object can go here");
}
```

`body(...)` should be **the last call:** `ResponseEntity` uses the **Builder design pattern.** `status` and `headers` return a builder, and the `body` call returns the final `ResponseEntity` object.

### No body? Use `build()`

```java
@GetMapping(path = "/get-user")
public ResponseEntity<Void> getUser() {

    HttpHeaders headers = new HttpHeaders();
    headers.add("My-Header1", "SomeValue1");
    headers.add("My-Header2", "SomeValue2");

    return ResponseEntity.status(HttpStatus.OK)
            .headers(headers)
            .build();
}
```

### Returning a plain object

By default `200 OK` is set as the status:

```java
@RestController
@RequestMapping(value = "/api/")
public class UserController {

    @GetMapping(path = "/get-user")
    public User getUser() {
        User responseObj = new User("XYZ", 28);
        return responseObj;
    }
}
```

Use `ResponseEntity` when you need to choose the status code or headers yourself.

### `@ResponseBody` once more

When we return a plain string or a POJO directly from the class, `@ResponseBody` is required. **Why?** It tells Spring to treat the value as the **response body and not the view.**

In the example above we did not use `@ResponseBody`, because **`@RestController` automatically puts `@ResponseBody` on all the methods.**

If you use **`@Controller`** instead, this code **will fail:**

```java
@Controller
@RequestMapping(value = "/api/")
public class UserController {

    @GetMapping(path = "/get-user")
    public String getUser() {
        return "XYZ";
    }
}
```

Because the return value is treated as a **view name,** and Spring Boot looks for a view file named `XYZ`, which does not exist (it ends in a `404` / `Circular view path` / template resolution error).

## 2. Status codes

### 2.1 `2xx` Success

The request received from the client was received and processed successfully.

| Code | Reason | Mostly used in | Details |
|---|---|---|---|
| **200** | OK | GET, POST (idempotent calls) | request is successful and we return a response body |
| **201** | Created | POST | request is successful and a **new resource is created** |
| **202** | Accepted | POST | request is accepted but **processing is not yet completed.** Batch processing like export, import, etc. |
| **204** | No Content | DELETE | request is successful and we are **not returning any data** in the response body |
| **206** | Partial Content | POST | request is partially successful, say during bulk addition of 100 users, 95 passed and 5 failed (the video uses it this way; strictly, 206 is defined for range requests, and many teams use `207 Multi-Status` for bulk results) |

### 2.2 `3xx` Redirection

The client must take an additional action to complete the request.

| Code | Reason | Mostly used when | Details |
|---|---|---|---|
| **301** | Moved Permanently | migrating from a legacy API to a new API | all requests should be directed to the new URI. It is the older code, the newer one is 308 |
| **308** | Permanent Redirect | migrating from a legacy API to a new API | same as 301 but it **does not allow the HTTP method to change** while redirecting (if the old call is POST, the new call must also be POST, which 301 relaxes) |
| **304** | Not Modified | GET | caching (see below) |

**304 flow:**

1. The client makes a GET call; the server returns it with a **`Last-Modified`** time in the header.
2. The client caches the response.
3. The client makes the GET call again and passes that time in the **`If-Modified-Since`** header.
4. The server checks the resource's last update time against what the client provided. If the resource is **not updated**, the server simply returns **`304 Not Modified`** (no body). If it **is modified**, the server processes the request as usual and returns the new values.

Avoid using 304 with PATCH: for example, you update a user's name but the name is already the same in the DB, so no update is required. In that case do **not** return 304; **`204 No Content` or `200 OK`** is more appropriate.

### 2.3 `4xx` Client errors (validation errors)

The client needs to pass a correct request to the server.

| Code | Reason | Details |
|---|---|---|
| **400** | Bad Request | the client is not passing the required details to process the request |
| **401** | Unauthorized | for any API which requires **authentication** (Bearer token, basic authentication, etc.) when the client tries to access it **without providing authentication details** |
| **403** | Forbidden | the client is **authenticated but does not have permission.** Example: only ADMIN can perform a certain operation, and the API is invoked by someone else |
| **404** | Not Found | the requested resource is not found by the server. Example: GET the user details with ID 123 but there is no such ID in the DB |
| **405** | Method Not Allowed | hitting a GET API with the POST HTTP method. In Spring Boot, `DispatcherServlet` might throw this error as the control does not even reach the controller |
| **422** | Unprocessable Entity | **your application's business validation** failed. Example: users from France are not allowed to open an account (country not supported yet) |
| **429** | Too Many Requests | rate limit exceeded. Rule: 1 user can make at most 10 calls per minute. If user 12345 makes the 11th call within a minute, that call fails with 429 |

> **Correction to the video's wording:** the original text says to return **401** when an API is invoked by a non-ADMIN. A caller that is logged in but lacks permission should get **403 Forbidden**; **401** is for "I don't know who you are" (missing/invalid credentials).

Most of these can be used with GET, POST, PATCH and DELETE alike.

### 2.4 `5xx` Server errors

The request failed at the server even though the client passed a valid request: something is wrong at the server.

| Code | Reason | Details |
|---|---|---|
| **500** | Internal Server Error | generic error code when no more specific code is suitable |
| **501** | Not Implemented | the API lacks the ability to fulfil the request. Or the API is in development and will be available in future |
| **502** | Bad Gateway | a server acting as a proxy got an invalid response from the upstream. Example: my application is deployed behind a reverse proxy (Nginx); if Nginx cannot communicate with my application (wrong port number, misconfiguration), it is eligible to return 502 |

(Related: `503 Service Unavailable` for overload or maintenance, and `504 Gateway Timeout` when the upstream does not answer in time.)

### 2.5 `1xx` Informational

An interim response to communicate the request's progress or status **before** the final request is processed.

**`100 Continue`** (used with POST of large bodies): before sending the request, the client checks with the server whether it can handle it.

1. The client adds a few things in the header first: `Content-Length: 1048576`, `Content-Type: multipart/form-data`, `Expect: 100-continue`.
2. The server sees `Expect: 100-continue`, which means the client is only checking. The server validates everything (authentication, authorization, content type, length, etc.).
3. If the server is okay, it returns **`100 Continue`.**
4. The client receives it and sends the actual request body, and the server processes it.

## 3. Returning the right code from Spring

```java
@PostMapping("/users")
public ResponseEntity<User> create(@RequestBody User u) {
    User saved = service.save(u);
    URI location = URI.create("/api/users/" + saved.getId());
    return ResponseEntity.created(location).body(saved);        // 201 + Location header
}

@DeleteMapping("/users/{id}")
public ResponseEntity<Void> delete(@PathVariable Long id) {
    service.delete(id);
    return ResponseEntity.noContent().build();                  // 204
}

@GetMapping("/users/{id}")
public ResponseEntity<User> get(@PathVariable Long id) {
    return service.find(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());         // 404
}
```

Shortcuts: `ResponseEntity.ok()`, `.created(uri)`, `.accepted()`, `.noContent()`, `.badRequest()`, `.notFound()`, `.status(HttpStatus.XXX)`. For error handling in one place, see [21 Exception Handling](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/21_Exception_Handling_Notes.md).

**In simple words:** the status code is the one-word answer ("done", "created", "you did it wrong", "we broke"), the headers are the envelope details and the body is the letter. `ResponseEntity` lets you fill all three.

---

<!-- nav -->
⬅ [19 Spring Boot – HATEOAS RESTful API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/19_HATEOAS_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [21 Spring Boot – Exception Handling](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/21_Exception_Handling_Notes.md) ➡
<!-- nav -->
