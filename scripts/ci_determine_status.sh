#!/bin/bash
# Агрегирует результаты предыдущих jobs для отправки уведомления.

# Этот скрипт НЕ запускается напрямую в шаге run,
# а вызывается из другого job'а (notify), который имеет доступ к результатам needs.

echo "===== Determining Final Workflow Status ====="

# --- Получение статусов из переменных окружения, установленных предыдущими jobs ---
# Эти переменные устанавливаются скриптами ci_lint.sh, ci_type_check.sh, ci_test.sh
# и передаются через $GITHUB_ENV.

LINT_STATUS=${LINTING_OUTCOME:-"UNKNOWN"}
MYPY_STATUS=${MYPY_OUTCOME:-"UNKNOWN"}
TESTS_STATUS=${TESTS_OUTCOME:-"UNKNOWN"}

echo "Status from jobs:"
echo "  - Linting: $LINT_STATUS"
echo "  - MyPy: $MYPY_STATUS"
echo "  - Tests: $TESTS_STATUS"

# --- Определение финального результата ---
# Если хоть одна проверка упала, весь workflow считается проваленным.
FINAL_OUTCOME="SUCCESS"
if [[ "$LINT_STATUS" == "FAILURE" ]] || [[ "$MYPY_STATUS" == "FAILURE" ]] || [[ "$TESTS_STATUS" == "FAILURE" ]]; then
    FINAL_OUTCOME="FAILURE"
fi

echo "Final Workflow Outcome: $FINAL_OUTCOME"

# --- Сохранение результата для использования в notify job ---
# Мы сохраняем его в файл, который затем будет прочитан notify job'ом.
# Это надежнее, чем пытаться передать через $GITHUB_ENV между разными jobs.
cat > workflow_status.env <<EOF
FINAL_OUTCOME=$FINAL_OUTCOME
LINT_STATUS=$LINT_STATUS
MYPY_STATUS=$MYPY_STATUS
TESTS_STATUS=$TESTS_STATUS
EOF

echo "Status summary saved to workflow_status.env"
echo "===== Status Determination Complete ====="