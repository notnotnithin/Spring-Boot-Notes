# Spring Boot – Security, Part 5: JWT Basics (Spring Boot #37)

<!-- nav -->
⬅ [36 Spring Boot – Security, Part 4: Basic Authentication](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/36_Security_Part4_Basic_Authentication_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [38 Spring Boot – Security, Part 6: JWT Authentication Implementation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/38_Security_Part6_JWT_Implementation_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1Rbi5j7aA0JEt_ctzQLwQCUXFxQ0Y04vZ/view?usp=drive_link (main: the "What is JWT" notes), plus the handwritten Security notes https://drive.google.com/file/d/141vCj7skqYhz12hdTGAyYns6Kw1CFCvG/view?usp=drive_link (covering Security Parts 1 to 9). The token structure and the tampering behaviour were checked by running the JWT code from [38 JWT Implementation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/38_Security_Part6_JWT_Implementation_Notes.md).

(The video lists "Part 5 and Part 6, JWT" as two files: this note is the concept part, [38](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/38_Security_Part6_JWT_Implementation_Notes.md) is the Spring implementation.)

## 1. What is JWT (JSON Web Token)

- It provides a **secure way of transmitting information between parties as a JSON object.**
- The information can be **verified because it is digitally signed** (using HMAC with a shared secret, or RSA with a public/private key pair).

**Advantages**

- **Compact:** because of its small size it can be sent inside an **HTTP header** itself, and its transmission is fast.
- **Self contained / stateless:** the **payload contains all the required information about the user,** so it **avoids querying the database.**
- Can be **signed using symmetric (HMAC) or asymmetric (RSA)** cryptography.
- **Built in expiry** mechanism.
- **Custom claims** (additional data) can be added to the JWT.

**Where to use JWT**

- **Authentication** (confirming the user identity).
- **Authorization** (checking the user permission before providing access to resources).
- **SSO (Single Sign On):** authenticate once and access multiple applications.

![JWT flow](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/37_Security_Part5_JWT_Basics_Notes-02.png)

1. **Login** with username and password to the authentication server.
2. The server **generates a token and returns it.**
3. The client **requests access to the user's resources** and sends the **token in the `Authorization` header.**
4. The **resource server authenticates the user using the token** and sends the response. (It validates the token's signature itself, or calls the authentication server to validate it.)

## 2. What was popular before JWT, and its problems: sessions

1. Login with username and password.
2. The authorization server **creates a session id and saves it in the DB** (with other user info needed for authorization).
3. It returns the **session id in a cookie.**
4. The client sends requests **with the cookie.**
5. The resource server **queries the DB** to check the session (and read the user info).
6. It sends the response.

**Disadvantage:** every request needs a **DB (or cache) lookup,** and the session store becomes a shared bottleneck in a distributed system ([35 form login disadvantages](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/35_Security_Part3_Form_Based_Authentication_Notes.md)). JWT removes that lookup.

## 3. JWT structure

```
aaaaaaaaaa.bbbbbbbbbb.cccccccccccc
 header     payload     signature
```

![JWT structure](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/37_Security_Part5_JWT_Basics_Notes-01.png)

**Header** (metadata about the token, including the algorithm used):

```json
{
  "typ": "JWT",
  "alg": "RSA",
  "kid": "sfdsf234234"
}
```

**Payload:** contains **claims** (in simple terms: user information or any additional information kept here):

```json
{
  "iss": "https://example.com/auth",
  "sub": "1234567890",
  "email": "ling@xyz.com",
  "exp": 1700000000
}
```

**Claims** are of three kinds:

- **Registered claims:** **predefined names and meanings** that other parties understand:
  - `iss` (issuer), `sub` (subject, usually the user id), `aud` (audience), `iat` (issued at), `nbf` (not before),
  - **`exp` (expiration time): after this time the token is not valid.**
- **Public claims:** shared and understood by **multiple parties.**
- **Private claims:** **custom claims intended for internal use only** (for example `role`, `tenantId`).

**Signature**, how it is created:

1. **Encode the JWT header and payload separately using Base64Url encoding.**
2. **Concatenate** the encoded header and payload with `.`: `XXXXXXXX.YYYYYYYY` (this is known as the **message**).
3. Use **RSA (asymmetric cryptography)** or **HMAC (symmetric cryptography)** to create the **digital signature** over that message: `RSASHA256(Base64UrlEncode(Header) + "." + Base64UrlEncode(Payload))`.
4. **Encode the signature** generated in the previous step.
5. **Concatenate** with `.`.

A JWT looks like `eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJib2IiLCJpYXQiOjE3OTYyODU5MTYsImV4cCI6MTc5NjI4NjgxNn0.<signature>`. Verified by decoding a real one:

```
header  = {"alg":"HS256"}
payload = {"sub":"bob","iat":1796285916,"exp":1796286816}
```

Sample API request:

```bash
curl --location --request GET 'https://examplehost.com:12345/api/resource' \
  --header 'Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJib2IifQ.kovaStKxwrSMekXZ014twoMelfs6PokV'
```

**Tamper proof:** the payload is only encoded, anybody can read it, but **if someone changes it (for example the role from `user` to `admin`) the recalculated signature will not match** the original, and the server rejects it. (Verified: replacing the payload and keeping the old signature gave `403`.)

## 4. Challenges with JWT

1. **Token invalidation.** Say I have blacklisted one user: how do I invalidate their token **before its expiry?**
   a. The server keeps a **list of blacklisted tokens,** and a DB/cache lookup is then required while validating (which brings back state).
   b. Or **change the secret key,** but this invalidates the JWT of **all** users.
   c. Or keep the **token very short lived.**
   d. Or use the **token only once.**
2. **A JWT is encoded, not encrypted,** so it is less secure: anybody can read the payload.
   a. Use **JWE** (JSON Web Encryption), i.e. **encrypt the payload part.** And never put secrets in the payload.
3. **Unsecured JWT with `"alg": "none"`:** such a JWT **must be rejected** (the attacker removes the signature and sets the algorithm to none).
4. **JWK exploit:** a public key embedded in the token itself **must not be used to verify the signature** (an attacker can sign with their own key and ship the matching public key in the header). A `jwk` header contains `e` (**exponent**) and `n` (**modulus**) which combined form the public key.
5. **Use `kid` in the header** to look up the public key at the authorization server's `https://<auth server domain>/.well-known/jwks.json` (a trusted source) to find the right public key.

## 5. Symmetric vs asymmetric signing

| | HMAC (HS256) | RSA (RS256) |
|---|---|---|
| Keys | one **shared secret** | **private key** signs, **public key** verifies |
| Who can create tokens | everybody who has the secret | only the holder of the private key |
| Typical use | one application signs and verifies | an auth server issues tokens, many resource servers only verify (they only need the public key) |
| Exchange | secret must be shared safely | public key can be published (JWKS) |

**In simple words:** a JWT is a signed note that says who you are and until when. Anyone can read it, but nobody can change it without breaking the signature, so a server can trust it without asking a database. The price: you cannot easily cancel one before it expires, so keep them short lived.

---

<!-- nav -->
⬅ [36 Spring Boot – Security, Part 4: Basic Authentication](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/36_Security_Part4_Basic_Authentication_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [38 Spring Boot – Security, Part 6: JWT Authentication Implementation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/38_Security_Part6_JWT_Implementation_Notes.md) ➡
<!-- nav -->
