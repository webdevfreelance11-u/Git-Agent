SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS rka_categories (
  id INT AUTO_INCREMENT PRIMARY KEY,
  slug VARCHAR(64) NOT NULL UNIQUE,
  label VARCHAR(128) NOT NULL,
  table_name VARCHAR(128) NOT NULL UNIQUE,
  position INT NOT NULL DEFAULT 0,
  enabled TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS repositories_design (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  link VARCHAR(500) NOT NULL UNIQUE,
  installing JSON NULL,
  description TEXT NULL,
  tags JSON NULL,
  category VARCHAR(64) NOT NULL,
  language VARCHAR(128) NULL,
  stars INT NULL,
  license VARCHAR(64) NULL,
  missing_fields JSON NULL,
  training_version INT NULL,
  collected_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_repositories_design_category (category),
  INDEX idx_repositories_design_language (language),
  INDEX idx_repositories_design_collected (collected_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS repositories_coding (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  link VARCHAR(500) NOT NULL UNIQUE,
  installing JSON NULL,
  description TEXT NULL,
  tags JSON NULL,
  category VARCHAR(64) NOT NULL,
  language VARCHAR(128) NULL,
  stars INT NULL,
  license VARCHAR(64) NULL,
  missing_fields JSON NULL,
  training_version INT NULL,
  collected_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_repositories_coding_category (category),
  INDEX idx_repositories_coding_language (language),
  INDEX idx_repositories_coding_collected (collected_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS repositories_ai (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  link VARCHAR(500) NOT NULL UNIQUE,
  installing JSON NULL,
  description TEXT NULL,
  tags JSON NULL,
  category VARCHAR(64) NOT NULL,
  language VARCHAR(128) NULL,
  stars INT NULL,
  license VARCHAR(64) NULL,
  missing_fields JSON NULL,
  training_version INT NULL,
  collected_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_repositories_ai_category (category),
  INDEX idx_repositories_ai_language (language),
  INDEX idx_repositories_ai_collected (collected_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS repositories_other (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  link VARCHAR(500) NOT NULL UNIQUE,
  installing JSON NULL,
  description TEXT NULL,
  tags JSON NULL,
  category VARCHAR(64) NOT NULL,
  language VARCHAR(128) NULL,
  stars INT NULL,
  license VARCHAR(64) NULL,
  missing_fields JSON NULL,
  training_version INT NULL,
  collected_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_repositories_other_category (category),
  INDEX idx_repositories_other_language (language),
  INDEX idx_repositories_other_collected (collected_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS repo_index (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  link VARCHAR(500) NOT NULL UNIQUE,
  category VARCHAR(64) NOT NULL,
  table_name VARCHAR(128) NOT NULL,
  table_id BIGINT NOT NULL,
  INDEX idx_repo_index_category (category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS training_profile (
  id INT PRIMARY KEY,
  profile JSON NOT NULL,
  approved_version INT NULL,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS training_versions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  profile JSON NOT NULL,
  note VARCHAR(255) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  approved_at DATETIME NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS agent_state (
  id INT PRIMARY KEY,
  state VARCHAR(20) NOT NULL DEFAULT 'untrained',
  paused TINYINT(1) NOT NULL DEFAULT 1,
  last_run DATETIME NULL,
  next_run DATETIME NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS agent_logs (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  run_id VARCHAR(64) NULL,
  repo_link VARCHAR(500) NULL,
  category VARCHAR(64) NULL,
  action ENUM('saved','skipped','failed') NOT NULL,
  reason TEXT NULL,
  timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_agent_logs_timestamp (timestamp),
  INDEX idx_agent_logs_category (category),
  INDEX idx_agent_logs_action (action)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO rka_categories (slug, label, table_name, position, enabled) VALUES
  ('design', 'Design', 'repositories_design', 1, 1),
  ('coding', 'Coding', 'repositories_coding', 2, 1),
  ('ai', 'AI', 'repositories_ai', 3, 1),
  ('other', 'Other', 'repositories_other', 4, 1);

INSERT INTO repositories_ai (name, link, installing, description, tags, category, language, stars, license, missing_fields, training_version, collected_at)
VALUES ('scikit-learn/scikit-learn', 'https://github.com/scikit-learn/scikit-learn', '["pip install .","make"]', 'Problem: .. -*- mode: rst -*- |GitHubActions| |Codecov| |CircleCI| |Nightly wheels| |Ruff| |PythonVersion| |PyPI| |DOI| |Benchmark| .. |GitHubActions| image:: https://github.com/scikit-learn/scikit-learn/actions/workflows/unit-tests.yml/badge.svg? :target: https://github.com/scikit-learn/scikit-learn/actions/workflows/unit-tests.yml?query=branch%3Amain .. |CircleCI| image:: https://circleci.com/gh/scikit-learn/scikit-learn/tree/main.svg?style=shield :target: https://circleci.com/gh/scikit-learn/scikit-learn .. |Codecov| image:: https://codecov.io/gh/scikit-learn/scikit-learn/branch/main/graph/badge.svg?token=Pk8G9gg3y9 :target: https://codecov.io/gh/scikit-learn/scikit-learn .. |Nightly wheels| image:: https://github.com/scikit-learn/scikit-learn/actions/workflows/wheels.yml/badge.svg?event=schedule :target: https://github.com/scikit-learn/scikit-learn/actions?query=workflow%3A%22Wheel+builder%22+event%3Aschedule .. |Ruff| image:: https://img.shields.io/badge/code%20style-ruff-000000.svg? :target: https://github.com/astral-sh/ruff .. |PythonVersion| image:: https://img.shields.io/pypi/pyversions/scikit-learn.svg? :target: https://pypi.org/project/scikit-learn/ .. |PyPI| image:: https://img.shields.io/pypi/v/scikit-learn :target: https://pypi.org/project/scikit-learn .. |DOI| image:: https://zenodo.org/badge/DOI/10.5281/zenodo.17880109.svg? :target: https://zenodo.org/badge/latestdoi/21369/scikit-learn/scikit-learn .. |Benchmark| image:: https://img.shields.io/badge/Benchmarked%20by-asv-blue :target: https://scikit-learn.org/scikit-learn-benchmarks .. |PythonMinVersion| replace:: 3.12 .. |NumPyMinVersion| replace:: 1.26.0 .. |SciPyMinVersion| replace:: 1.11.4 .. |JoblibMinVersion| replace:: 1.4.0 .. |NarwhalsMinVersion| replace:: 2.0.1 .. |ThreadpoolctlMinVersion| replace:: 3.5.0\n\nMain modules: Top-level directories and files: AGENTS.md, CITATION.cff, CODE_OF_CONDUCT.md, CONTRIBUTING.md, COPYING, Makefile, README.rst, SECURITY.md, asv_benchmarks, benchmarks, build_tools, cibuildwheel.toml, doc, examples, maint_tools, meson.build, pyproject.toml, sklearn\n\nUsage: Install with: pip install .; make', '["data-analysis","data-science","machine-learning","python","statistics"]', 'ai', 'Python', 68341, 'BSD-3-Clause', '[]', 864689466, '2026-11-28 07:52:46')
ON DUPLICATE KEY UPDATE name = VALUES(name), installing = VALUES(installing), description = VALUES(description), tags = VALUES(tags), category = VALUES(category), language = VALUES(language), stars = VALUES(stars), license = VALUES(license), missing_fields = VALUES(missing_fields), training_version = VALUES(training_version), collected_at = VALUES(collected_at);

INSERT INTO repo_index (link, category, table_name, table_id)
SELECT 'https://github.com/scikit-learn/scikit-learn', 'ai', 'repositories_ai', id FROM repositories_ai WHERE link = 'https://github.com/scikit-learn/scikit-learn'
ON DUPLICATE KEY UPDATE category = VALUES(category), table_name = VALUES(table_name), table_id = VALUES(table_id);

INSERT INTO repositories_ai (name, link, installing, description, tags, category, language, stars, license, missing_fields, training_version, collected_at)
VALUES ('apache/tvm', 'https://github.com/apache/tvm', '["pip install ."]', 'Problem: Open Machine Learning Compiler Framework ============================================== [Documentation](https://tvm.apache.org/docs) | [Contributors](CONTRIBUTORS.md) | [Community](https://tvm.apache.org/community) | [Release Notes](NEWS.md) Apache TVM is an open machine learning compilation framework, following the following principles: - Python-first development that enables quick customization of machine learning compiler pipelines. - Universal deployment to bring models into minimum deployable modules. License ------- TVM is licensed under the [Apache-2.0](LICENSE) license. Getting Started --------------- Check out the [TVM Documentation](https://tvm.apache.org/docs/) site for installation instructions, tutorials, examples, and more. The [Getting Started with TVM](https://tvm.apache.org/docs/get_started/overview.html) tutorial is a great place to start. Contribute to TVM ----------------- TVM adopts the Apache committer model. We aim to create an open-source project maintained and owned by the community. Check out the [Contributor Guide](https://tvm.apache.org/docs/contribute/). History and Acknowledgement --------------------------- TVM started as a research project for deep learning compilation. The first version of the project benefited a lot from the following projects: - [Halide](https://github.com/halide/Halide): Part of TVM''s TIR and arithmetic simplification module originates from Halide. We also learned and adapted some parts of the lowering pipeline from Halide. - [Loopy](https://github.com/inducer/loopy): use of integer set analysis and its loop transformation primitives. - [Theano](https://github.com/Theano/Theano): the design inspiration of symbolic scan operator for recurrence. Since then, the project has gone through several rounds of redesigns. The c\n\nMain modules: Top-level directories and files: 3rdparty, AGENTS.md, CMakeLists.txt, CONTRIBUTORS.md, KEYS, LICENSE, NOTICE, README.md, apps, ci, cmake, docker, docs, include, jvm, licenses, pyproject.toml, python, src, tests, web\n\nUsage: Install with: pip install .', '["compiler","deep-learning","gpu","javascript","machine-learning","metal","opencl","performance","rocm","spirv"]', 'ai', 'Python', 13925, 'Apache-2.0', '[]', 864689466, '2026-11-28 07:52:48')
ON DUPLICATE KEY UPDATE name = VALUES(name), installing = VALUES(installing), description = VALUES(description), tags = VALUES(tags), category = VALUES(category), language = VALUES(language), stars = VALUES(stars), license = VALUES(license), missing_fields = VALUES(missing_fields), training_version = VALUES(training_version), collected_at = VALUES(collected_at);

INSERT INTO repo_index (link, category, table_name, table_id)
SELECT 'https://github.com/apache/tvm', 'ai', 'repositories_ai', id FROM repositories_ai WHERE link = 'https://github.com/apache/tvm'
ON DUPLICATE KEY UPDATE category = VALUES(category), table_name = VALUES(table_name), table_id = VALUES(table_id);

INSERT INTO repositories_ai (name, link, installing, description, tags, category, language, stars, license, missing_fields, training_version, collected_at)
VALUES ('onnx/onnx', 'https://github.com/onnx/onnx', '["pip install onnx # or pip install onnx[reference] for optional reference implementation dependencies","pip install pytest","pip install ."]', 'Problem: [](https://pypi.org/project/onnx) [](https://github.com/onnx/onnx/actions/workflows/main.yml) [](https://bestpractices.coreinfrastructure.org/projects/3313) [](https://api.securityscorecards.dev/projects/github.com/onnx/onnx) [](https://slsa.dev) [](https://api.reuse.software/info/github.com/onnx/onnx) [](https://github.com/astral-sh/ruff) [](https://docs.python.org/3/c-api/stable.html) [Open Neural Network Exchange (ONNX)](https://onnx.ai) is an open ecosystem that empowers AI developers to choose the right tools as their project evolves. ONNX provides an open source format for AI models, both deep learning and traditional ML. It defines an extensible computation graph model, as well as definitions of built-in operators and standard data types. Currently we focus on the capabilities needed for inferencing (scoring). ONNX is [widely supported](http://onnx.ai/supported-tools) and can be found in many frameworks, tools, and hardware. Enabling interoperability between different frameworks and streamlining the path from research to production helps increase the speed of innovation in the AI community. We invite the community to join us and further evolve ONNX.\n\nMain modules: Top-level directories and files: AGENTS.md, CLAUDE.md, CMakeLists.txt, CODEOWNERS, CODE_OF_CONDUCT.md, CONTRIBUTING.md, INSTALL.md, LICENSE, LICENSES, NOTICE, README.md, RELEASE-MANAGEMENT.md, REUSE.toml, ROADMAP.md, SECURITY.md, VERSION_NUMBER, cmake, codecov.yml, community, docs, onnx, pixi.lock, pixi.toml, pyproject.toml, renovate.json5\n\nUsage: ONNX released packages are published in PyPi. ```sh pip install onnx # or pip install onnx[reference] for optional reference implementation dependencies ``` [ONNX weekly packages](https://pypi.org/project/onnx-weekly/) are published in PyPI to enable experimentation and early testing. Detailed install instructions, including Common Build Options and Common Errors can be found [here](https://github.com/onnx/onnx/blob/main/INSTALL.md)', '["ai","artificial-intelligence","deep-learning","deep-neural-networks","dnn","keras","machine-learning","ml","neural-network","onnx"]', 'ai', 'Python', 21769, 'Apache-2.0', '[]', 864689466, '2026-11-28 07:52:50')
ON DUPLICATE KEY UPDATE name = VALUES(name), installing = VALUES(installing), description = VALUES(description), tags = VALUES(tags), category = VALUES(category), language = VALUES(language), stars = VALUES(stars), license = VALUES(license), missing_fields = VALUES(missing_fields), training_version = VALUES(training_version), collected_at = VALUES(collected_at);

INSERT INTO repo_index (link, category, table_name, table_id)
SELECT 'https://github.com/onnx/onnx', 'ai', 'repositories_ai', id FROM repositories_ai WHERE link = 'https://github.com/onnx/onnx'
ON DUPLICATE KEY UPDATE category = VALUES(category), table_name = VALUES(table_name), table_id = VALUES(table_id);

INSERT INTO repositories_ai (name, link, installing, description, tags, category, language, stars, license, missing_fields, training_version, collected_at)
VALUES ('stfc/qiskit-machine-learning', 'https://github.com/stfc/qiskit-machine-learning', '["pip install qiskit-machine-learning","pip install -r requirements.txt","pip install .","make"]', 'Problem: An open-source library built on Qiskit for quantum machine learning tasks at scale on quantum hardware and classical simulators\n\nMain modules: Top-level directories and files: AGENTS.md, AI_POLICY.md, CITATION.bib, CLAUDE.md, CODE_OF_CONDUCT.md, CONTRIBUTING.md, LICENSE.txt, MANIFEST.in, Makefile, README.md, SECURITY.md, constraints.txt, docs, mypy.ini, pyproject.toml, qiskit_machine_learning, releasenotes, requirements-dev.txt, requirements.txt, setup.py, test, tools, tox.ini\n\nUsage: We encourage installing Qiskit Machine Learning via the `pip` tool, a `Python` package manager. ```bash pip install qiskit-machine-learning ``` `pip` will install all dependencies automatically, so that you will always have the most recent stable version. If you want to work instead on the very latest _work-in-progress_ versions of Qiskit Machine Learning, either to try features ahead of their official release or if you want to contribute to the library, then you can install from source. For more details on how to do so and much more, follow the instructions in the [documentation](https://stfc.github.io/qiskit-machine-learning/getting_started.html#installation).', '["machine-learning","qiskit","quantum-computing"]', 'ai', 'Python', 1116, 'Apache-2.0', '[]', 864689466, '2026-11-28 07:52:52')
ON DUPLICATE KEY UPDATE name = VALUES(name), installing = VALUES(installing), description = VALUES(description), tags = VALUES(tags), category = VALUES(category), language = VALUES(language), stars = VALUES(stars), license = VALUES(license), missing_fields = VALUES(missing_fields), training_version = VALUES(training_version), collected_at = VALUES(collected_at);

INSERT INTO repo_index (link, category, table_name, table_id)
SELECT 'https://github.com/stfc/qiskit-machine-learning', 'ai', 'repositories_ai', id FROM repositories_ai WHERE link = 'https://github.com/stfc/qiskit-machine-learning'
ON DUPLICATE KEY UPDATE category = VALUES(category), table_name = VALUES(table_name), table_id = VALUES(table_id);

INSERT INTO repositories_ai (name, link, installing, description, tags, category, language, stars, license, missing_fields, training_version, collected_at)
VALUES ('kubeflow/pipelines', 'https://github.com/kubeflow/pipelines', '["pip install .","go mod download","make"]', 'Problem: [Kubeflow](https://www.kubeflow.org/) is a machine learning (ML) toolkit that is dedicated to making deployments of ML workflows on Kubernetes simple, portable, and scalable. **Kubeflow pipelines** are reusable end-to-end ML workflows built using the Kubeflow Pipelines SDK. The Kubeflow pipelines service has the following goals: * End to end orchestration: enabling and simplifying the orchestration of end to end machine learning pipelines * Easy experimentation: making it easy for you to try numerous ideas and techniques, and manage your various trials/experiments. * Easy re-use: enabling you to re-use components and pipelines to quickly cobble together end to end solutions, without having to re-build each time.\n\nMain modules: Top-level directories and files: ADOPTERS.md, AGENTS.md, AUTHORS, CHANGELOG.md, CLAUDE.md, CODE_OF_CONDUCT.md, CONTRIBUTING.md, LICENSE, Makefile, OWNERS, README.md, RELEASE.md, ROADMAP.md, SECURITY.md, VERSION, api, backend, components, developer_guide.md, docs, frontend, go.mod, go.sum, hack, images\n\nUsage: * Kubeflow Pipelines can be installed as part of the [Kubeflow Platform](https://www.kubeflow.org/docs/started/installing-kubeflow/#kubeflow-platform). Alternatively you can deploy [Kubeflow Pipelines](https://www.kubeflow.org/docs/components/pipelines/operator-guides/installation/) as a standalone service. * Pipeline execution uses the [Argo Emissary executor](https://argo-workflows.readthedocs.io/en/latest/workflow-executors/), which is independent of the Kubernetes container runtime.', '["data-science","kubeflow","kubeflow-pipelines","kubernetes","machine-learning","mlops","pipeline"]', 'ai', 'Python', 4271, 'Apache-2.0', '[]', 864689466, '2026-11-28 07:52:53')
ON DUPLICATE KEY UPDATE name = VALUES(name), installing = VALUES(installing), description = VALUES(description), tags = VALUES(tags), category = VALUES(category), language = VALUES(language), stars = VALUES(stars), license = VALUES(license), missing_fields = VALUES(missing_fields), training_version = VALUES(training_version), collected_at = VALUES(collected_at);

INSERT INTO repo_index (link, category, table_name, table_id)
SELECT 'https://github.com/kubeflow/pipelines', 'ai', 'repositories_ai', id FROM repositories_ai WHERE link = 'https://github.com/kubeflow/pipelines'
ON DUPLICATE KEY UPDATE category = VALUES(category), table_name = VALUES(table_name), table_id = VALUES(table_id);

INSERT INTO repositories_ai (name, link, installing, description, tags, category, language, stars, license, missing_fields, training_version, collected_at)
VALUES ('replicate/cog', 'https://github.com/replicate/cog', '["docker run -d -p 5000:5000 --gpus all my-classification-model","brew install replicate/tap/cog","pip install .","go mod download","make"]', 'Problem: It''s really hard for researchers to ship machine learning models to production. Part of the solution is Docker, but it is so complex to get it to work: Dockerfiles, pre-/post-processing, Flask servers, CUDA versions. More often than not the researcher has to sit down with an engineer to get the damn thing deployed. [Andreas](https://github.com/andreasjansson) and [Ben](https://github.com/bfirsh) created Cog. Andreas used to work at Spotify, where he built tools for building and deploying ML models with Docker. Ben worked at Docker, where he created [Docker Compose](https://github.com/docker/compose). We realized that, in addition to Spotify, other companies were also using Docker to build and deploy machine learning models. [Uber](https://eng.uber.com/michelangelo-pyml/) and others have built similar systems. So, we''re making an open source version so other people can do this too. Hit us up if you''re interested in using it or want to collaborate with us. Email us at [team@replicate.com](mailto:team@replicate.com).\n\nMain modules: Top-level directories and files: AGENTS.md, CLAUDE.md, CONTRIBUTING.md, DESIGN.md, LICENSE, Makefile, README.md, VERSION.txt, architecture, cmd, crates, docs, examples, go.mod, go.sum, integration-tests, mise.lock, mise.toml, mkdocs.yml, noxfile.py, opencode.json, pkg, playground, pyproject.toml, python\n\nUsage: Choose your platform for installation instructions. macOS The easiest way to install Cog on macOS is with Homebrew: ```console brew install replicate/tap/cog ``` You can also use the install script: ```sh', '["ai","containers","cuda","docker","machine-learning","pytorch","tensorflow"]', 'ai', 'Go', 9498, 'Apache-2.0', '[]', 864689466, '2026-11-28 07:52:55')
ON DUPLICATE KEY UPDATE name = VALUES(name), installing = VALUES(installing), description = VALUES(description), tags = VALUES(tags), category = VALUES(category), language = VALUES(language), stars = VALUES(stars), license = VALUES(license), missing_fields = VALUES(missing_fields), training_version = VALUES(training_version), collected_at = VALUES(collected_at);

INSERT INTO repo_index (link, category, table_name, table_id)
SELECT 'https://github.com/replicate/cog', 'ai', 'repositories_ai', id FROM repositories_ai WHERE link = 'https://github.com/replicate/cog'
ON DUPLICATE KEY UPDATE category = VALUES(category), table_name = VALUES(table_name), table_id = VALUES(table_id);

INSERT INTO repositories_ai (name, link, installing, description, tags, category, language, stars, license, missing_fields, training_version, collected_at)
VALUES ('NabidAlam/road-to-machine-learning', 'https://github.com/NabidAlam/road-to-machine-learning', '["git clone https://github.com/NabidAlam/road-to-machine-learning.git","pip install -r requirements.txt","pip install jupyter notebook"]', 'Problem: ﻿# Road to ML: From Basics to Advanced Topics [](https://github.com/NabidAlam/road-to-machine-learning/stargazers) [](https://github.com/NabidAlam/road-to-machine-learning/network/members) [](https://github.com/NabidAlam/road-to-machine-learning/issues) [](https://github.com/NabidAlam/road-to-machine-learning/blob/main/LICENSE) [](CONTRIBUTING.md) [](https://github.com/sponsors/NabidAlam) [](https://www.youtube.com/@NabidInMotion?sub_confirmation=1) **A comprehensive, step-by-step guide to learning Machine Learning from absolute basics to advanced topics** *Structured path for beginners • 26 Learning Modules • 23 Real-World Projects • Deployment and MLOps topics* [Start Here](START-HERE.md) • [How to Use the Study Hub](HOW_TO_USE_THE_STUDY_HUB.md) • [Foundation & job readiness](FOUNDATION_AND_JOB_READINESS.md) • [Get Started](#getting-started) • [Learning Path](#learning-path) • [Projects](#stage-9-projects) • [System Design](system-design/README.md) • [Full-stack AI](resources/career_roadmap_guide.md#full-stack-ai-engineer) • [Feedback](#contributing) --- [](https://www.youtube.com/playlist?list=PLCAuWzdnX8zIhdfVRWfUc8FUhTWKROb4p) **Watch the full playlist on YouTube**\n\nMain modules: **Goal**: Master critical skills for real-world ML applications **Note**: These modules can be learned in parallel with other phases or integrated earlier in your learning journey: - **DSA (recommended for interviews)**: Follow the [DSA Course (Python)](resources/dsa_course_python.md) alongside these modules to build strong coding + problem-solving fundamentals - **SQL** is **Stage 1.5 (Module 19)**, not part of this stage; see above - **Imbalanced Data** is most useful after Stage 2 (Classification) when you encounter real-world datasets - **Model Explainability** is valuable after Stage 3 (Advanced ML) when working with complex models - **20-handling-imbalanced-data** - Understanding Imbalanced Data Problems - Resampling Techniques (SMOTE, ADASYN, Undersampling, Combined) - Algorithm-Level Solutions (Class Weights, Threshold Tuning, Cost-Sensitive Learning) - Appropriate Evaluation Metrics (PR-AUC, F1-Score) - Complete Workflow Examples - Best Practices and Common Pitfalls - **Suggested Timing**: Best learned after Stage 2 (Classification) or Stage 3 (Advanced ML) - **21-model-explainability** - Feature Importance Methods (Tree-based, Permutation) - SHAP (SHapley Additive exPlanations): Tree, Kernel, and Advanced - LIME (Local Interpretable Model-agnostic Explanations) - Partial Dependence Plots (PDP) and ICE Plots - Model Interpretation Best Practices - Regulatory Compliance and Ethical AI - **Suggested Timing**: Best learned after Stage 3 (Advanced ML) or Stage 5 (Deep Learning)\n\nUsage: If you want **ML plus product engineering** (TypeScript, APIs, databases, Next.js, containers, and AI features in production), use this sequence: 1. Skim the role overview: [Full-Stack AI Engineer](resources/career_roadmap_guide.md#full-stack-ai-engineer) 2. Work through [in-repo lesson chapters](resources/full_stack_track/README.md) (Phases A–H) 3. Follow the [Full-Stack AI Engineer Blueprint](resources/full_stack_ai_engineer_roadmap.md) for deliverables, external free links, and portfolio milestones Keep progressing through the numbered **00–25** modules for core ML depth in parallel when you can.', '[]', 'ai', 'Python', 1299, 'MIT', '["tags"]', 864689466, '2026-11-28 07:52:57')
ON DUPLICATE KEY UPDATE name = VALUES(name), installing = VALUES(installing), description = VALUES(description), tags = VALUES(tags), category = VALUES(category), language = VALUES(language), stars = VALUES(stars), license = VALUES(license), missing_fields = VALUES(missing_fields), training_version = VALUES(training_version), collected_at = VALUES(collected_at);

INSERT INTO repo_index (link, category, table_name, table_id)
SELECT 'https://github.com/NabidAlam/road-to-machine-learning', 'ai', 'repositories_ai', id FROM repositories_ai WHERE link = 'https://github.com/NabidAlam/road-to-machine-learning'
ON DUPLICATE KEY UPDATE category = VALUES(category), table_name = VALUES(table_name), table_id = VALUES(table_id);

INSERT INTO repositories_ai (name, link, installing, description, tags, category, language, stars, license, missing_fields, training_version, collected_at)
VALUES ('lutzroeder/netron', 'https://github.com/lutzroeder/netron', '["pip install .","npm install"]', 'Problem: Netron is a viewer for neural network, deep learning and machine learning models. Netron supports ONNX, TensorFlow Lite, PyTorch, torch.export, ExecuTorch, TorchScript, TensorFlow, Core ML, OpenVINO, Keras, Caffe, Darknet, Safetensors and NumPy. Netron has experimental support for MLIR, JAX, GGUF, RKNN, ncnn, MNN, PaddlePaddle and scikit-learn.\n\nMain modules: Top-level directories and files: CITATION.cff, CONTRIBUTING.md, LICENSE, README.md, eslint.config.js, package-lock.json, package.js, package.json, package.py, publish, pyproject.toml, source, test, tools\n\nUsage: **Browser**: [**Start**](https://netron.app) the browser version. **macOS**: [**Download**](https://github.com/lutzroeder/netron/releases/latest) the `.dmg` file or run `brew install --cask netron`. **Linux**: [**Download**](https://github.com/lutzroeder/netron/releases/latest) the `.deb` or `.rpm` file. **Windows**: [**Download**](https://github.com/lutzroeder/netron/releases/latest) the `.exe` installer or run `winget install -s winget netron`. **Python**: `pip install netron`, then run `netron [FILE]` or `netron.start(''[FILE]'')`.', '["ai","coreml","deep-learning","deeplearning","keras","machine-learning","machinelearning","ml","neural-network","numpy"]', 'ai', 'JavaScript', 33735, 'MIT', '[]', 864689466, '2026-11-28 07:53:01')
ON DUPLICATE KEY UPDATE name = VALUES(name), installing = VALUES(installing), description = VALUES(description), tags = VALUES(tags), category = VALUES(category), language = VALUES(language), stars = VALUES(stars), license = VALUES(license), missing_fields = VALUES(missing_fields), training_version = VALUES(training_version), collected_at = VALUES(collected_at);

INSERT INTO repo_index (link, category, table_name, table_id)
SELECT 'https://github.com/lutzroeder/netron', 'ai', 'repositories_ai', id FROM repositories_ai WHERE link = 'https://github.com/lutzroeder/netron'
ON DUPLICATE KEY UPDATE category = VALUES(category), table_name = VALUES(table_name), table_id = VALUES(table_id);

INSERT INTO agent_logs (run_id, repo_link, category, action, reason, timestamp)
VALUES
('run-b5834115e8dd', 'https://github.com/yanshengjia/ml-road', NULL, 'skipped', 'excluded keyword (practice)', '2026-11-28 07:52:44'),
('run-b5834115e8dd', 'https://github.com/rohitg00/ai-engineering-from-scratch', NULL, 'skipped', 'excluded keyword (tutorial)', '2026-11-28 07:52:44'),
('run-b5834115e8dd', 'https://github.com/labmlai/annotated_deep_learning_paper_implementations', NULL, 'skipped', 'excluded keyword (tutorial)', '2026-11-28 07:52:44'),
('run-b5834115e8dd', 'https://github.com/openai/openai-cua-sample-app', NULL, 'skipped', 'excluded keyword (sample)', '2026-11-28 07:52:44'),
('run-b5834115e8dd', 'https://github.com/scikit-learn/scikit-learn', 'ai', 'saved', 'saved in ai; ai scored 6 above threshold (topics=machine-learning; keywords=machine learning; language=python); candidates: ai=6 (topics=machine-learning; keywords=machine learning; language=python); design=0; coding=3 (keywords=testing; language=python); marketing=2 (language=python)', '2026-11-28 07:52:46'),
('run-b5834115e8dd', 'https://github.com/apache/tvm', 'ai', 'saved', 'saved in ai; ai scored 10 above threshold (topics=deep-learning,machine-learning; keywords=deep learning,machine learning; language=python); candidates: ai=10 (topics=deep-learning,machine-learning; keywords=deep learning,machine learning; language=python); design=0; coding=7 (topics=compiler; keywords=compiler,framework; language=python); marketing=2 (language=python)', '2026-11-28 07:52:48'),
('run-b5834115e8dd', 'https://github.com/onnx/onnx', 'ai', 'saved', 'saved in ai; ai scored 18 above threshold (topics=ai,artificial-intelligence,deep-learning,machine-learning; keywords=deep learning,inference,machine learning,neural; language=python); candidates: ai=18 (topics=ai,artificial-intelligence,deep-learning,machine-learning; keywords=deep learning,inference,machine learning,neural; language=python); design=0; coding=4 (keywords=api,testing; language=python); marketing=2 (language=python)', '2026-11-28 07:52:50'),
('run-b5834115e8dd', 'https://github.com/stfc/qiskit-machine-learning', 'ai', 'saved', 'saved in ai; ai scored 8 above threshold (topics=machine-learning; keywords=machine learning,neural,vector; language=python); candidates: ai=8 (topics=machine-learning; keywords=machine learning,neural,vector; language=python); design=0; coding=6 (keywords=api,framework,library,testing; language=python); marketing=2 (language=python)', '2026-11-28 07:52:52'),
('run-b5834115e8dd', 'https://github.com/kubeflow/pipelines', 'ai', 'saved', 'saved in ai; ai scored 6 above threshold (topics=machine-learning; keywords=machine learning; language=python); candidates: ai=6 (topics=machine-learning; keywords=machine learning; language=python); design=0; coding=5 (keywords=api,backend,sdk; language=python); marketing=2 (language=python)', '2026-11-28 07:52:53'),
('run-b5834115e8dd', 'https://github.com/replicate/cog', 'ai', 'saved', 'saved in ai; ai scored 9 above threshold (topics=ai,machine-learning; keywords=fine-tuning,inference,machine learning); candidates: ai=9 (topics=ai,machine-learning; keywords=fine-tuning,inference,machine learning); design=0; coding=3 (keywords=api; language=go); marketing=0', '2026-11-28 07:52:55'),
('run-b5834115e8dd', 'https://github.com/nabidalam/road-to-machine-learning', 'ai', 'saved', 'saved in ai; ai scored 11 above threshold (keywords=computer vision,deep learning,llm,machine learning,neural,nlp; language=python); candidates: ai=11 (keywords=computer vision,deep learning,llm,machine learning,neural,nlp; language=python); design=0; coding=7 (keywords=authentication,backend,database,testing,tooling; language=python); marketing=3 (keywords=analytics; language=python)', '2026-11-28 07:52:57'),
('run-b5834115e8dd', 'https://github.com/automl/auto-sklearn', 'ai', 'failed', 'description has 47 words; minimum is 60', '2026-11-28 07:52:59'),
('run-b5834115e8dd', 'https://github.com/lutzroeder/netron', 'ai', 'saved', 'saved in ai; ai scored 12 above threshold (topics=ai,deep-learning,machine-learning; keywords=deep learning,machine learning,neural); candidates: ai=12 (topics=ai,deep-learning,machine-learning; keywords=deep learning,machine learning,neural); design=2 (language=javascript); coding=0; marketing=2 (language=javascript)', '2026-11-28 07:53:01');

INSERT INTO training_profile (id, profile, approved_version) VALUES (1, '{"name":"Quality-first AI, design, API and marketing profile","include_terms":["machine learning","design system","rest api","marketing automation","deep learning","ux design","graphql","seo","llm","ui kit","cli framework","growth marketing","rag","graphic design","sdk library","marketing analytics","computer vision","figma tailwind","compiler","content marketing","ai agent","component library","backend framework","crm","tokenizer","web design","devops tooling","email marketing"],"include_topics":["machine-learning","design-system","api","marketing","deep-learning","ui","graphql","seo","llm","ux","cli","growth","generative-ai","figma","developer-tools","analytics","ai-agents","web-design","framework","marketing-automation","transformers","tailwindcss","database","email-marketing","nlp","component-library","testing","advertising"],"languages":["Python","TypeScript","JavaScript","Go","Rust","Java","PHP","CSS","HTML","Jupyter Notebook"],"min_stars":200,"updated_within_months":6,"licenses":["MIT","Apache-2.0","BSD-3-Clause","GPL-3.0","MPL-2.0"],"owners_include":["openai","vercel","langchain-ai","shadcn-ui","huggingface","tailwindlabs","figma","google-research","meta-llama"],"owners_exclude":[],"repos_exclude":[],"keywords_exclude":["tutorial","homework","assignment","interview","practice","sample","awesome-list","cheatsheet"],"skip_forks":true,"skip_archived":true,"fields":["name","link","installing","description","tags","category","language","stars","license"],"description_rules":{"min_words":60,"required_sections":["problem","modules","usage"]},"limits":{"max_per_run":8,"max_per_day":200,"max_per_category_per_day":{"ai":70,"design":50,"coding":50,"marketing":20,"other":10},"run_interval_hours":1},"missing_data":{"store_null":true,"list_missing_fields":true},"categories":[{"slug":"ai","label":"AI / ML / DL / LLM","threshold":3.0,"position":1,"keywords":["machine learning","deep learning","llm","neural","transformer","rag","vector","nlp","computer vision","diffusion","agent","tokenizer","ai tokens","prompt","inference","fine-tuning"],"topics":["machine-learning","deep-learning","llm","ai","artificial-intelligence","generative-ai","ai-agents","transformers","nlp","computer-vision","rag","vector-database","tokenizer","prompt-engineering"],"languages":["Python","Jupyter Notebook","C++"],"daily_limit":70},{"slug":"design","label":"Graphic / UX / UI Design","threshold":3.0,"position":2,"keywords":["ui kit","design system","ux","user experience","graphic design","figma","tailwind","css","component library","icon","illustration","typography","web design","dashboard","landing page"],"topics":["design-system","ui","ux","figma","graphic-design","web-design","css","tailwindcss","component-library","icons","illustration","typography","frontend"],"languages":["CSS","HTML","TypeScript","JavaScript"],"daily_limit":50},{"slug":"coding","label":"Coding / API / Tools","threshold":3.0,"position":3,"keywords":["api","rest api","graphql","framework","cli","sdk","library","backend","database","devops","testing","compiler","tooling","authentication","api gateway"],"topics":["api","rest-api","graphql","cli","framework","backend","developer-tools","sdk","database","testing","devops","compiler"],"languages":["Python","Go","Rust","Java","TypeScript","PHP","Ruby"],"daily_limit":50},{"slug":"marketing","label":"Marketing / SEO / Growth","threshold":3.0,"position":4,"keywords":["marketing","seo","growth","campaign","analytics","content marketing","email marketing","crm","lead generation","advertising"],"topics":["marketing","seo","growth","analytics","marketing-automation","email-marketing","advertising","crm"],"languages":["TypeScript","JavaScript","Python","PHP"],"daily_limit":20},{"slug":"other","label":"Other","threshold":0.0,"position":5,"keywords":[],"topics":[],"languages":[],"daily_limit":10}]}', 864689466)
ON DUPLICATE KEY UPDATE profile = VALUES(profile), approved_version = VALUES(approved_version);

INSERT INTO training_versions (id, profile, note, approved_at) VALUES (864689466, '{"name":"Quality-first AI, design, API and marketing profile","include_terms":["machine learning","design system","rest api","marketing automation","deep learning","ux design","graphql","seo","llm","ui kit","cli framework","growth marketing","rag","graphic design","sdk library","marketing analytics","computer vision","figma tailwind","compiler","content marketing","ai agent","component library","backend framework","crm","tokenizer","web design","devops tooling","email marketing"],"include_topics":["machine-learning","design-system","api","marketing","deep-learning","ui","graphql","seo","llm","ux","cli","growth","generative-ai","figma","developer-tools","analytics","ai-agents","web-design","framework","marketing-automation","transformers","tailwindcss","database","email-marketing","nlp","component-library","testing","advertising"],"languages":["Python","TypeScript","JavaScript","Go","Rust","Java","PHP","CSS","HTML","Jupyter Notebook"],"min_stars":200,"updated_within_months":6,"licenses":["MIT","Apache-2.0","BSD-3-Clause","GPL-3.0","MPL-2.0"],"owners_include":["openai","vercel","langchain-ai","shadcn-ui","huggingface","tailwindlabs","figma","google-research","meta-llama"],"owners_exclude":[],"repos_exclude":[],"keywords_exclude":["tutorial","homework","assignment","interview","practice","sample","awesome-list","cheatsheet"],"skip_forks":true,"skip_archived":true,"fields":["name","link","installing","description","tags","category","language","stars","license"],"description_rules":{"min_words":60,"required_sections":["problem","modules","usage"]},"limits":{"max_per_run":8,"max_per_day":200,"max_per_category_per_day":{"ai":70,"design":50,"coding":50,"marketing":20,"other":10},"run_interval_hours":1},"missing_data":{"store_null":true,"list_missing_fields":true},"categories":[{"slug":"ai","label":"AI / ML / DL / LLM","threshold":3.0,"position":1,"keywords":["machine learning","deep learning","llm","neural","transformer","rag","vector","nlp","computer vision","diffusion","agent","tokenizer","ai tokens","prompt","inference","fine-tuning"],"topics":["machine-learning","deep-learning","llm","ai","artificial-intelligence","generative-ai","ai-agents","transformers","nlp","computer-vision","rag","vector-database","tokenizer","prompt-engineering"],"languages":["Python","Jupyter Notebook","C++"],"daily_limit":70},{"slug":"design","label":"Graphic / UX / UI Design","threshold":3.0,"position":2,"keywords":["ui kit","design system","ux","user experience","graphic design","figma","tailwind","css","component library","icon","illustration","typography","web design","dashboard","landing page"],"topics":["design-system","ui","ux","figma","graphic-design","web-design","css","tailwindcss","component-library","icons","illustration","typography","frontend"],"languages":["CSS","HTML","TypeScript","JavaScript"],"daily_limit":50},{"slug":"coding","label":"Coding / API / Tools","threshold":3.0,"position":3,"keywords":["api","rest api","graphql","framework","cli","sdk","library","backend","database","devops","testing","compiler","tooling","authentication","api gateway"],"topics":["api","rest-api","graphql","cli","framework","backend","developer-tools","sdk","database","testing","devops","compiler"],"languages":["Python","Go","Rust","Java","TypeScript","PHP","Ruby"],"daily_limit":50},{"slug":"marketing","label":"Marketing / SEO / Growth","threshold":3.0,"position":4,"keywords":["marketing","seo","growth","campaign","analytics","content marketing","email marketing","crm","lead generation","advertising"],"topics":["marketing","seo","growth","analytics","marketing-automation","email-marketing","advertising","crm"],"languages":["TypeScript","JavaScript","Python","PHP"],"daily_limit":20},{"slug":"other","label":"Other","threshold":0.0,"position":5,"keywords":[],"topics":[],"languages":[],"daily_limit":10}]}', 'Generated by GitHub Actions', NOW())
ON DUPLICATE KEY UPDATE profile = VALUES(profile), note = VALUES(note);

INSERT INTO agent_state (id, state, paused, last_run, next_run) VALUES (1, 'active', 0, '2026-11-28 07:53:01', NULL)
ON DUPLICATE KEY UPDATE state = 'active', paused = 0, last_run = VALUES(last_run);

INSERT INTO agent_logs (run_id, repo_link, category, action, reason, timestamp)
VALUES
('run-a0ba21619430', '', NULL, 'skipped', 'run interval has not passed', '2026-11-28 07:55:17');

INSERT INTO agent_logs (run_id, repo_link, category, action, reason, timestamp)
VALUES
('run-e45fbe96f496', '', NULL, 'skipped', 'run interval has not passed', '2026-11-28 07:56:59');

INSERT INTO agent_logs (run_id, repo_link, category, action, reason, timestamp)
VALUES
('run-0eb8d821ca7d', '', NULL, 'skipped', 'run interval has not passed', '2026-11-28 08:09:44');

