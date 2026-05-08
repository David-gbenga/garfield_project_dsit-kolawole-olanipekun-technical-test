#!/bin/bash
# Verification script to ensure repository is complete and working

set -e

echo "🔍 Verifying Garfield Technical Test Repository"
echo "================================================"
echo ""

# Color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check functions
check_pass() {
    echo -e "${GREEN}✓${NC} $1"
}

check_fail() {
    echo -e "${RED}✗${NC} $1"
    exit 1
}

check_warn() {
    echo -e "${YELLOW}⚠${NC} $1"
}

# 1. Check directory structure
echo "1. Checking directory structure..."
required_dirs=(
    "src/api"
    "src/workflows"
    "src/clients"
    "src/prompts"
    "src/config"
    "src/utils"
    "tests"
    "infrastructure/terraform/modules"
    "infrastructure/terraform/environments/dev"
    "infrastructure/terraform/environments/preprod"
    "infrastructure/terraform/environments/prod"
    "infrastructure/docker"
    ".github/workflows"
    "examples"
    "scripts"
)

for dir in "${required_dirs[@]}"; do
    if [ -d "$dir" ]; then
        check_pass "Directory exists: $dir"
    else
        check_fail "Missing directory: $dir"
    fi
done
echo ""

# 2. Check required files
echo "2. Checking required files..."
required_files=(
    "README.md"
    "PROBLEM.md"
    "ARCHITECTURE.md"
    "SUBMISSION.md"
    "pyproject.toml"
    ".env.example"
    ".gitignore"
    "src/api/main.py"
    "src/workflows/simple_query.py"
    "src/workflows/state.py"
    "src/clients/athena_client.py"
    "tests/conftest.py"
    "tests/test_api.py"
    "infrastructure/terraform/modules/ecs/main.tf"
    ".github/workflows/test.yml"
    ".github/workflows/deploy-dev.yml"
)

for file in "${required_files[@]}"; do
    if [ -f "$file" ]; then
        check_pass "File exists: $file"
    else
        check_fail "Missing file: $file"
    fi
done
echo ""

# 3. Check Python syntax
echo "3. Checking Python syntax..."
if command -v python3 &> /dev/null; then
    python_files=$(find src tests -name "*.py" 2>/dev/null || true)
    if [ -n "$python_files" ]; then
        for file in $python_files; do
            if python3 -m py_compile "$file" 2>/dev/null; then
                check_pass "Valid Python: $file"
            else
                check_fail "Syntax error in: $file"
            fi
        done
    fi
else
    check_warn "Python3 not found, skipping syntax check"
fi
echo ""

# 4. Check dependencies
echo "4. Checking dependencies..."
if [ -f "pyproject.toml" ]; then
    required_deps=("fastapi" "uvicorn" "langgraph" "pydantic" "pytest")
    for dep in "${required_deps[@]}"; do
        if grep -q "$dep" pyproject.toml; then
            check_pass "Dependency listed: $dep"
        else
            check_fail "Missing dependency: $dep"
        fi
    done
else
    check_fail "pyproject.toml not found"
fi
echo ""

# 5. Check Terraform files
echo "5. Checking Terraform structure..."
terraform_modules=("networking" "iam" "ecs" "alb" "athena" "ecr")
for module in "${terraform_modules[@]}"; do
    module_dir="infrastructure/terraform/modules/$module"
    if [ -d "$module_dir" ]; then
        if [ -f "$module_dir/main.tf" ] && [ -f "$module_dir/variables.tf" ] && [ -f "$module_dir/outputs.tf" ]; then
            check_pass "Complete Terraform module: $module"
        else
            check_fail "Incomplete Terraform module: $module"
        fi
    else
        check_fail "Missing Terraform module: $module"
    fi
done
echo ""

# 6. Check GitHub workflows
echo "6. Checking GitHub Actions workflows..."
workflows=("test.yml" "build-image.yml" "deploy-dev.yml" "deploy-preprod.yml" "deploy-prod.yml")
for workflow in "${workflows[@]}"; do
    workflow_file=".github/workflows/$workflow"
    if [ -f "$workflow_file" ]; then
        if grep -q "jobs:" "$workflow_file"; then
            check_pass "Valid workflow: $workflow"
        else
            check_fail "Invalid workflow (no jobs): $workflow"
        fi
    else
        check_fail "Missing workflow: $workflow"
    fi
done
echo ""

# 7. Check documentation
echo "7. Checking documentation..."
doc_files=("README.md" "PROBLEM.md" "ARCHITECTURE.md" "SUBMISSION.md")
for doc in "${doc_files[@]}"; do
    if [ -f "$doc" ]; then
        word_count=$(wc -w < "$doc")
        if [ "$word_count" -gt 500 ]; then
            check_pass "Documentation sufficient: $doc ($word_count words)"
        else
            check_warn "Documentation may be too short: $doc ($word_count words)"
        fi
    else
        check_fail "Missing documentation: $doc"
    fi
done
echo ""

# 8. Check examples
echo "8. Checking example files..."
if [ -f "examples/simple_questions.txt" ] && [ -f "examples/complex_questions.txt" ]; then
    simple_count=$(wc -l < "examples/simple_questions.txt")
    complex_count=$(wc -l < "examples/complex_questions.txt")
    check_pass "Example files present (simple: $simple_count lines, complex: $complex_count lines)"
else
    check_fail "Missing example files"
fi
echo ""

# 9. Check scripts are executable
echo "9. Checking scripts..."
scripts=("scripts/local-setup.sh" "scripts/run-tests.sh")
for script in "${scripts[@]}"; do
    if [ -f "$script" ]; then
        if [ -x "$script" ]; then
            check_pass "Executable script: $script"
        else
            check_warn "Script not executable (fixing): $script"
            chmod +x "$script"
        fi
    else
        check_fail "Missing script: $script"
    fi
done
echo ""

# 10. Summary
echo "================================================"
echo "✅ Repository verification complete!"
echo ""
echo "Repository is ready for use as a technical test."
echo ""
echo "Next steps:"
echo "  1. Run: uv sync --extra dev"
echo "  2. Run: uv run pytest"
echo "  3. Run: uv run uvicorn src.api.main:app --reload"
echo "  4. Test: curl http://localhost:8000/"
echo ""
echo "See BUILD_SUMMARY.md for complete build details."
