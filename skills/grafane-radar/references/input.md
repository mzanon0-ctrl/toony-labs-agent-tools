# A first capability assessment

The request describes a task and the inventory against which to check it. Use one requirement with an ID, operation, accepted data format, runtime and concrete acceptance criteria. The caller can mark a resource available, missing or unknown, and a permission granted, denied or unknown. An open inventory can contain unregistered tools. Mark an inventory closed only when its scope is complete for this requirement.

The example calls the operation `epub.inspect`. The chosen tool must accept the requested EPUB format and runtime. A declaration, a caller-attested demonstration and a matching pinned receipt are different reliability thresholds. With the included synthetic demonstration, RADAR recommends the existing checker. To compare outcomes, run the two other included examples. A missing file asks for clarification. An available file and an empty tool inventory lead to a dated catalogue comparison.

The result includes the action, selected IDs, classification, reasons and candidate sources. If no candidate fits the declared constraints, report that gap. For optional candidates, their public source and observed price are in the result. Prices reflect the December 3, 2026 snapshot. The user can verify price and access at the named provider before proceeding.

The portable edition accepts UTF-8 JSON up to 256 KiB and uses [the distributed request schema](request.schema.json). It handles one independent requirement, rejects a custom catalogue and writes to standard output. The catalogue contains publicly documented capability and price observations. Entry descriptions are supplier metadata. The assessment makes zero network requests.
