# Release process

KubeDrill follows a lightweight release workflow for maintaining a reliable local-first practice tool.

1. Run the core unit suite and CLI smoke test from a clean source checkout.
2. Review the changed scenarios, reference solutions and grading criteria.
3. Confirm the Core tests workflow passes on all supported Python versions.
4. Run the optional live smoke workflow before claiming support for real-cluster features.
5. Update the changelog, validation record, known limitations and version metadata.
6. Publish a versioned release after review, with source and package artifacts if available.

Release artifacts must exclude local practice history, kubeconfigs, credentials and environment files. Experimental integrations should remain clearly labeled until end-to-end validation is complete.
