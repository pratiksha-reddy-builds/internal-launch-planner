"""Connectors: the tools Newsroom's agents use to read from and write to the company's systems."""

import truststore

# Use the operating system's trusted certificates for HTTPS (OpenRouter, Pinecone, GitHub),
# so networks that inspect TLS with their own certificate authority still verify.
truststore.inject_into_ssl()
