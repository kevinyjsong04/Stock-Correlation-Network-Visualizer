# Contributing to Stock Correlation Network Visualizer

Thank you for your interest in contributing! This document provides guidelines and instructions for contributing to the project.

## Development Setup

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/Stock-Correlation-Network-Visualizer.git
cd Stock-Correlation-Network-Visualizer
```

### 2. Set Up Environment

```bash
# Using the setup script (recommended)
bash scripts/setup_environment.sh

# Or manually with conda
conda env create -f environment.yml
conda activate stock-correlation-viz
```

### 3. Verify Installation

```bash
# Run setup tests
pytest tests/test_setup.py

# Or quick check
python -c "import pandas, numpy, networkx, dash; print('All dependencies installed!')"
```

## Development Workflow

### Before Starting Work

1. **Read the documentation**:
   - [README.md](README.md) - Project overview
   - [.cursorrules](.cursorrules) - Development guidelines
   - [DEVELOPMENT_PLAN.md](DEVELOPMENT_PLAN.md) - Current tasks and roadmap

2. **Check the development plan**:
   - Look for tasks marked ⏸️ (Backlog) or 🔍 (Planning)
   - Avoid duplicating work in progress (🚧)

3. **Create a feature branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```

### During Development

1. **Follow coding standards**:
   - Use type hints for all function parameters and returns
   - Write docstrings (Google or NumPy style)
   - Follow PEP 8 style guidelines
   - Use meaningful variable names
   - Add comments for complex logic

2. **Write tests**:
   - Add unit tests for new functions
   - Aim for >80% code coverage
   - Run tests frequently: `pytest tests/`

3. **Update documentation**:
   - Update docstrings
   - Update relevant markdown files
   - Update DEVELOPMENT_PLAN.md with progress

4. **Code quality checks**:
   ```bash
   # Format code
   black src/ tests/
   isort src/ tests/
   
   # Check style
   flake8 src/ tests/
   
   # Type checking
   mypy src/
   ```

### After Implementation

1. **Run the full test suite**:
   ```bash
   pytest tests/ -v
   ```

2. **Check coverage**:
   ```bash
   pytest tests/ --cov=src --cov-report=html
   # View report: open htmlcov/index.html
   ```

3. **Update DEVELOPMENT_PLAN.md**:
   - Move task from Backlog to Complete
   - Document any findings or changes
   - Add any new tasks discovered

4. **Commit your changes**:
   ```bash
   git add .
   git commit -m "feat: add descriptive commit message"
   ```
   
   Follow [Conventional Commits](https://www.conventionalcommits.org/):
   - `feat:` - New feature
   - `fix:` - Bug fix
   - `docs:` - Documentation changes
   - `test:` - Test additions or changes
   - `refactor:` - Code refactoring
   - `perf:` - Performance improvements
   - `style:` - Code style changes (formatting, etc.)

5. **Push and create pull request**:
   ```bash
   git push origin feature/your-feature-name
   ```

## Code Style Guidelines

### Python Style

- Follow PEP 8
- Line length: 88 characters (Black default)
- Use type hints everywhere
- Prefer explicit over implicit
- Use f-strings for formatting

Example:
```python
from typing import List, Dict
import pandas as pd

def compute_correlation(
    prices: pd.DataFrame,
    window: int = 60,
    method: str = "pearson"
) -> pd.DataFrame:
    """Compute rolling correlation matrix.
    
    Args:
        prices: DataFrame with stock prices (columns=tickers)
        window: Rolling window size in days
        method: Correlation method ('pearson', 'spearman', 'kendall')
    
    Returns:
        DataFrame containing correlation values
        
    Raises:
        ValueError: If window is larger than data length
    """
    if window > len(prices):
        raise ValueError(f"Window ({window}) exceeds data length ({len(prices)})")
    
    # Implementation here
    ...
```

### Documentation Style

- Use Google-style docstrings
- Document all parameters, returns, and exceptions
- Include usage examples for complex functions
- Keep documentation in sync with code

### Testing Style

- One test file per module: `test_<module_name>.py`
- Use descriptive test names: `test_<function>_<scenario>_<expected_result>`
- Use fixtures for common setup
- Test edge cases and error conditions

Example:
```python
def test_compute_correlation_with_valid_data_returns_matrix():
    """Test that correlation computation returns correct shape."""
    # Arrange
    prices = create_sample_prices()
    
    # Act
    result = compute_correlation(prices, window=60)
    
    # Assert
    assert result.shape == (len(prices.columns), len(prices.columns))
```

## Project-Specific Guidelines

### Financial Data Handling

- Always use log returns for correlation analysis
- Handle missing data explicitly (document assumptions)
- Validate data ranges (prices > 0, correlations in [-1, 1])
- Document any data transformations

### Network Analysis

- Use NetworkX for graph operations
- Cache expensive computations (MST, community detection)
- Document algorithm complexity
- Test with both small and large networks

### Visualization

- Keep callback functions focused and testable
- Use configuration for default parameters
- Handle loading states appropriately
- Test responsive behavior

## Common Tasks

### Adding a New Analytical Function

1. Create function in appropriate module (e.g., `src/analytics/`)
2. Add type hints and docstring
3. Write unit tests in `tests/`
4. Add integration test if needed
5. Update relevant documentation
6. Add to DEVELOPMENT_PLAN.md if it's a new feature

### Adding a New Visualization Component

1. Create component in `src/visualization/`
2. Add to layout in `src/visualization/layouts.py`
3. Add callbacks in `src/visualization/callbacks.py`
4. Test rendering manually
5. Update user guide documentation

### Fixing a Bug

1. Write a failing test that reproduces the bug
2. Fix the bug
3. Verify test passes
4. Check for similar issues elsewhere
5. Update documentation if behavior changed

## Getting Help

- Check [DEVELOPMENT_PLAN.md](DEVELOPMENT_PLAN.md) for context
- Read existing code for patterns
- Ask questions in issues or discussions
- Reach out to team members

## Review Process

### Pull Request Checklist

Before submitting a PR, ensure:

- [ ] Code follows style guidelines
- [ ] All tests pass
- [ ] New code has tests (aim for >80% coverage)
- [ ] Documentation is updated
- [ ] DEVELOPMENT_PLAN.md is updated
- [ ] Commit messages are clear and descriptive
- [ ] No unnecessary files included
- [ ] Code is properly formatted (Black, isort)

### Review Criteria

Reviewers will check:

- **Correctness**: Does the code do what it's supposed to?
- **Tests**: Are there adequate tests?
- **Documentation**: Is the code well-documented?
- **Style**: Does it follow project conventions?
- **Performance**: Are there obvious inefficiencies?
- **Security**: Are there any security concerns?

## License

By contributing, you agree that your contributions will be licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

Thank you for contributing to Stock Correlation Network Visualizer! 🎉

