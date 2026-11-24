# Storing passwords safely

Servers should never store passwords in plain text or with reversible encryption. They store a one-way hash so that a database leak does not directly reveal passwords.

General-purpose hashes such as SHA-256 are designed to be fast, which helps attackers: a GPU can try billions of guesses per second. Password hashing functions are deliberately slow and tunable. bcrypt has a cost factor that doubles the work for each increment. scrypt and Argon2 are also memory-hard, which makes large-scale GPU and ASIC attacks more expensive. Argon2id won the Password Hashing Competition and is the common recommendation for new systems.

A salt is a random value generated per password and stored next to the hash. Salts make identical passwords produce different hashes and defeat precomputed rainbow tables. A pepper is an extra secret kept outside the database, for example in a secrets manager, so that a database dump alone is not enough to start cracking.

When users log in, the server recomputes the hash with the stored salt and parameters and compares the result in constant time. When hardware gets faster, raise the cost and rehash each password the next time its owner logs in successfully.
