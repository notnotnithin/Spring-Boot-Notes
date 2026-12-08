# Spring Boot – Exception Handling (Spring Boot #21)

<!-- nav -->
⬅ [20 Spring Boot – ResponseEntity and Response Codes](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/20_Response_Entity_and_Response_Codes_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [22 Spring Boot – JPA, Part 1: JDBC and JdbcTemplate](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/22_JPA_Part1_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1TczdAMC2Lcj8ZP6ecS9ruLneEAuIzf-v/view?usp=drive_link (main, the full typed notes), plus the handwritten version https://drive.google.com/file/d/1JgtoXbqSdqMYvNbAh-ygaMs0h6m5TRPl/view?usp=drive_link. Every behaviour below was run on Spring Boot 3.5 and matched.

## 1. Classes involved in handling an exception

![Resolver hierarchy](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/21_Exception_Handling_Notes-01.png)

| Class | Role |
|---|---|
| `HandlerExceptionResolver` (interface) | root of all resolvers |
| `HandlerExceptionResolverComposite` | holds the resolvers and runs them **from left to right** |
| `ExceptionHandlerExceptionResolver` | handles `@ExceptionHandler` and `@ControllerAdvice` |
| `ResponseStatusExceptionResolver` | handles exceptions annotated with `@ResponseStatus` |
| `DefaultHandlerExceptionResolver` | handles **Spring framework** exceptions (method not allowed, missing parameter, ...) |
| `DefaultErrorAttributes` | fills the default error response when nobody handled the exception |

### Sequence when any exception occurs

![Sequence](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/21_Exception_Handling_Notes-02.png)

## 2. Seeing the flow with an example (no handling at all)

```java
@RestController
@RequestMapping(value = "/api/")
public class UserController {

    @GetMapping(path = "/get-user")
    public String getUser() {
        throw new NullPointerException("throwing null pointer exception for testing");
    }
}
```

Output (`GET /api/get-user`): status **500**, with the default body:

```json
{
    "timestamp": "2024-10-22T16:36:34.796+00:00",
    "status": 500,
    "error": "Internal Server Error",
    "path": "/api/get-user"
}
```

Now with our own exception carrying a status and a message:

```java
@GetMapping(path = "/get-user")
public String getUser() {
    throw new CustomException(HttpStatus.BAD_REQUEST, "request is not correct, UserID is missing");
}

public class CustomException extends RuntimeException {

    HttpStatus status;
    String message;

    CustomException(HttpStatus status, String message) {
        this.status = status;
        this.message = message;
    }

    public HttpStatus getStatus() {
        return status;
    }

    @Override
    public String getMessage() {
        return message;
    }
}
```

**Again the output is the same: 500 and no message.** (Verified.)

### Why is the output the same?

Why is our `BAD_REQUEST` (400) and our message not shown? In both examples **we did not create the `ResponseEntity`**; we only threw an exception, and some other class creates the response. Exception **resolvers** look at the exception, and `NullPointerException` and our `CustomException` are understood by **none of the 3 resolvers**, so status and message are not set. Control reaches **`DefaultErrorAttributes`** (through Boot's `/error` endpoint), which fills the response with **default values**:

```java
@RequestMapping
public ResponseEntity<Map<String, Object>> error(HttpServletRequest request) {

    HttpStatus status = this.getStatus(request);

    if (status == HttpStatus.NO_CONTENT) {
        return new ResponseEntity(status);
    } else {
        Map<String, Object> body = this.getErrorAttributes(request,
                this.getErrorAttributeOptions(request, MediaType.ALL));
        return new ResponseEntity(body, status);
    }
}
```

Note that the **message is left out of the default body** (Spring Boot 2.3+). It appears only with:

```properties
server.error.include-message=always
```

(Verified: with this property the NPE message and our message show up, still with status 500 for `CustomException`.)

## 3. Option 1: full control by returning the `ResponseEntity` ourselves

If we need full control and do not want to rely on the exception resolvers, we create the `ResponseEntity` ourselves:

```java
@GetMapping(path = "/get-user")
public ResponseEntity<?> getUser() {
    try {
        // your business logic and validations...
        throw new CustomException(HttpStatus.BAD_REQUEST, "UserID is missing");
    } catch (CustomException e) {
        ErrorResponse errorResponse =
                new ErrorResponse(new Date(), e.getMessage(), e.getStatus().value());
        return new ResponseEntity<>(errorResponse, e.getStatus());
    } catch (Exception e) {
        ErrorResponse errorResponse =
                new ErrorResponse(new Date(), e.getMessage(), HttpStatus.INTERNAL_SERVER_ERROR.value());
        return new ResponseEntity<>(errorResponse, HttpStatus.INTERNAL_SERVER_ERROR);
    }
}

public class ErrorResponse {

    private Date timestamp;
    private String msg;
    private int status;

    public ErrorResponse(Date timestamp, String msg, int status) {
        this.msg = msg;
        this.status = status;
        this.timestamp = timestamp;
    }

    public Date getTimestamp() { return timestamp; }
    public String getMessage() { return msg; }
    public int getStatus() { return status; }
}
```

It works, but every controller method needs the same try/catch. The next options remove that duplication.

## 4. Option 2: `@ExceptionHandler` (handled by `ExceptionHandlerExceptionResolver`)

This resolver is responsible for the annotations **`@ExceptionHandler`** and **`@ControllerAdvice`.**

### 4.1 Controller level exception handling

```java
@RestController
@RequestMapping(value = "/api/")
public class UserController {

    @GetMapping(path = "/get-user")
    public ResponseEntity<?> getUser() {
        // your business logic and validations...
        throw new CustomException(HttpStatus.BAD_REQUEST, "UserID is missing");
    }

    @ExceptionHandler(CustomException.class)
    public ResponseEntity<String> handleCustomException(CustomException ex) {
        return new ResponseEntity<>(ex.getMessage(), ex.getStatus());
    }
}
```

The handler method is called whenever a method **of this controller** throws `CustomException`.

**Returning an error response object** instead of just a message:

```java
@ExceptionHandler(CustomException.class)
public ResponseEntity<Object> handleCustomException(CustomException ex) {

    ErrorResponse errorResponse =
            new ErrorResponse(new Date(), ex.getMessage(), ex.getStatus().value());

    return new ResponseEntity<>(errorResponse, ex.getStatus());
}
```

**Multiple `@ExceptionHandler` in a single controller:**

```java
@GetMapping(path = "/get-user-history")
public ResponseEntity<?> getUserHistory() {
    throw new IllegalArgumentException("inappropriate arguments passed");
}

@ExceptionHandler(CustomException.class)
public ResponseEntity<String> handleCustomException(CustomException ex) {
    return new ResponseEntity<>(ex.getMessage(), ex.getStatus());
}

@ExceptionHandler(IllegalArgumentException.class)
public ResponseEntity<String> handleIllegalArgument(IllegalArgumentException ex) {
    return new ResponseEntity<>(ex.getMessage(), HttpStatus.BAD_REQUEST);
}
```

**One `@ExceptionHandler` handling multiple exceptions:**

```java
@ExceptionHandler({CustomException.class, IllegalArgumentException.class})
public ResponseEntity<String> handleCustomException(Exception ex) {
    return new ResponseEntity<>(ex.getMessage(), HttpStatus.BAD_REQUEST);
}
```

**An `@ExceptionHandler` that does not return a `ResponseEntity`** and lets `DefaultErrorAttributes` create the body:

```java
@ExceptionHandler(CustomException.class)
public void handleCustomException(HttpServletResponse response, CustomException ex) throws IOException {
    response.sendError(HttpStatus.BAD_REQUEST.value(), ex.message);
}
```

`sendError` hands over to the `/error` handling, so the body is the default error JSON with status 400, and the **message shows only with `server.error.include-message=always`:**

```properties
server.error.include-message=always
```

### 4.2 Global exception handling: `@ControllerAdvice`

**Problem with controller level `@ExceptionHandler`:** if multiple controllers throw the same type of exception, we repeat the same handling in each controller: **code duplication.** Put it in one place:

```java
@ControllerAdvice
public class GlobalExceptionHandling {

    @ExceptionHandler(CustomException.class)
    public ResponseEntity<String> handleCustomException(CustomException ex) {
        return new ResponseEntity<>(ex.message + ": from GlobalExceptionHandler", ex.getStatus());
    }
}
```

(For a REST API use `@RestControllerAdvice`, which is `@ControllerAdvice` + `@ResponseBody`. With a plain `@ControllerAdvice` and `ResponseEntity` return values, as here, both work.)

### Which one wins: controller level or global?

If both exist for the same exception:

```java
@RestController
@RequestMapping(value = "/api/")
public class UserController {

    @GetMapping(path = "/get-user")
    public ResponseEntity<?> getUser() {
        throw new CustomException(HttpStatus.BAD_REQUEST, "UserID is missing");
    }

    @ExceptionHandler(CustomException.class)
    public ResponseEntity<String> handleCustomException(CustomException ex) {
        return new ResponseEntity<>(ex.message + ": from Controller ExceptionHandler", ex.getStatus());
    }
}

@ControllerAdvice
public class GlobalExceptionHandling {

    @ExceptionHandler(CustomException.class)
    public ResponseEntity<String> handleCustomException(CustomException ex) {
        return new ResponseEntity<>(ex.message + ": from GlobalExceptionHandler", ex.getStatus());
    }
}
```

The response says `... : from Controller ExceptionHandler`: the **controller level handler has the higher priority** (verified); the global one is the fallback for everything the controller does not handle.

### Which one wins when two handlers can handle the exception?

It always follows the **class hierarchy, from the bottom to the top:** first look for the **exact match**, if not found check its **parent**, and so on.

```java
@ControllerAdvice
public class GlobalExceptionHandling {

    @ExceptionHandler(CustomException.class)
    public ResponseEntity<String> handleCustomException(CustomException ex) {
        return new ResponseEntity<>(ex.message, ex.getStatus());
    }

    @ExceptionHandler(RuntimeException.class)
    public ResponseEntity<String> handleRuntimeException(RuntimeException ex) {
        return new ResponseEntity<>(ex.getMessage(), HttpStatus.INTERNAL_SERVER_ERROR);
    }
}
```

`CustomException extends RuntimeException`, so a thrown `CustomException` is handled by `handleCustomException` (the closest type), and any other runtime exception falls to `handleRuntimeException`. (Verified with a parent/child pair: the child handler was used.)

## 5. Option 3: `@ResponseStatus` (handled by `ResponseStatusExceptionResolver`)

Handles **uncaught exceptions annotated with `@ResponseStatus`.**

### Use case 1: above an exception class

```java
@ResponseStatus(HttpStatus.BAD_REQUEST)
public class CustomException extends RuntimeException {

    CustomException(String message) {
        super(message);
    }
}

@GetMapping(path = "/get-user")
public ResponseEntity<?> getUser() {
    throw new CustomException("UserID is missing");
}
```

Result: status **400 Bad Request**, with the default error body (the message again needs `server.error.include-message=always`).

With a **reason:**

```java
@ResponseStatus(value = HttpStatus.BAD_REQUEST, reason = "Invalid Request Passed")
public class CustomException extends RuntimeException {

    HttpStatus status;

    CustomException(HttpStatus status, String message) {
        super(message);
        this.status = status;
    }
}
```

Now the `message` field of the default body is the **reason** ("Invalid Request Passed"), not the exception message, and the status is the one on the annotation (400), whatever `status` the object carries (verified).

### Use case 2: above an `@ExceptionHandler` method

`ResponseStatusExceptionResolver` handles uncaught exceptions annotated with `@ResponseStatus`; but if `@ResponseStatus` is used **with an `@ExceptionHandler`** then it is **not** handled by that resolver; it is handled by the Spring request handling mechanism itself, and the result can surprise you:

```java
@GetMapping(path = "/get-user")
public ResponseEntity<?> getUser() {
    throw new CustomException(HttpStatus.INTERNAL_SERVER_ERROR, "UserID is missing");
}

@ExceptionHandler(CustomException.class)
@ResponseStatus(value = HttpStatus.BAD_REQUEST, reason = "Invalid Request Sent")
public ResponseEntity<Object> handleCustomException(CustomException e) {
    return new ResponseEntity<>("you are not authorized", HttpStatus.FORBIDDEN);
}
```

The client gets **400 `Invalid Request Sent`** (the default error body), **not** the `403 you are not authorized` that the method returns: because `reason` is set, Spring uses `sendError` and the returned `ResponseEntity` is ignored (verified).

What if the `@ExceptionHandler` sets the status itself with `response.sendError(...)`?

```java
@ExceptionHandler(CustomException.class)
@ResponseStatus(value = HttpStatus.BAD_REQUEST, reason = "Invalid Request Sent")
public void handleCustomException(CustomException e, HttpServletResponse response) throws IOException {
    response.sendError(HttpStatus.FORBIDDEN.value(), "you are not authorized");
}
```

Same story: `@ResponseStatus` is applied and the manual `sendError` does not win. So it is **advisable not to use `@ExceptionHandler` and `@ResponseStatus` together,** to avoid confusion. If you must, use it like this (the handler does nothing and the annotation provides the status):

```java
@ExceptionHandler(CustomException.class)
@ResponseStatus(value = HttpStatus.BAD_REQUEST, reason = "Invalid Request Sent")
public void handleCustomException(CustomException e) {
    // do nothing here
}
```

(Without `reason`, `@ResponseStatus(HttpStatus.BAD_REQUEST)` on the handler method is the common clean form: it sets the status and the handler's return value becomes the body.)

`ResponseStatusException` is a related option: throw `new ResponseStatusException(HttpStatus.NOT_FOUND, "no such user")` anywhere and `ResponseStatusExceptionResolver` produces a 404 with no extra class (verified).

## 6. Option 4: `DefaultHandlerExceptionResolver`

Handles **Spring framework related exceptions only**, like `HttpRequestMethodNotSupportedException` (405), `NoResourceFoundException` (404), missing request parameters and type mismatches (400). We normally do not touch it, but to customise the body for those cases you can handle the same exception types in a `@ControllerAdvice` (it runs first). Verified: `POST` to a GET-only URL returned the default `405 Method Not Allowed` body.

## 7. Which option to use?

| Need | Use |
|---|---|
| a status and message from a custom exception, in one place | `@ControllerAdvice` + `@ExceptionHandler` returning `ResponseEntity<ErrorResponse>` (the standard choice) |
| exceptions specific to one controller | `@ExceptionHandler` in that controller (wins over the advice) |
| a quick fixed status for an exception class | `@ResponseStatus` on the exception class |
| throw with a status without declaring a new class | `ResponseStatusException` |
| complete control for one endpoint | build the `ResponseEntity` yourself |
| everything else | the default `DefaultErrorAttributes` body (message hidden unless `server.error.include-message=always`) |

**In simple words:** when something throws, Spring asks three helpers one after another: "do you have a handler for this?", "does this exception carry a status label?", "is this one of my own Spring errors?". If nobody answers, Spring writes a plain default error. Put one `@ControllerAdvice` in your project so you answer every question yourself, in the same JSON shape.

---

<!-- nav -->
⬅ [20 Spring Boot – ResponseEntity and Response Codes](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/20_Response_Entity_and_Response_Codes_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [22 Spring Boot – JPA, Part 1: JDBC and JdbcTemplate](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/22_JPA_Part1_Notes.md) ➡
<!-- nav -->
