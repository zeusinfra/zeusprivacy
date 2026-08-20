# Monitoring Engine

A primeira entrega V3 suporta o ciclo `ONE_TIME` por `POST /api/monitoring/run`. O ciclo reutiliza as fontes habilitadas e selecionadas, registra um novo scan e devolve uma comparação operacional básica dos findings atuais: novos, persistentes e removidos.

Jobs `DAILY`, `WEEKLY` e `MONTHLY` devem ser ativados somente quando o operador configurar o agendador do Windows e aceitar o escopo da automação. O sistema não consulta fontes sem capacidade declarada, não executa ações diante de CAPTCHA ou login e não trata ausência de dados como prova de ausência total.

A regressão de privacidade deve ser interpretada em conjunto com o Privacy Score. Uma nova exposição ou um achado persistente pode reduzir o score; uma remoção confirmada pode melhorá-lo. Toda mudança exige revisão humana antes de uma nova remoção.
