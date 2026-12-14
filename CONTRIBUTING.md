# Como ajudar

Obrigado pelo interesse. O objetivo do projeto é ser prático: quem trabalha com
saúde pública, e não programa, deve conseguir uma resposta com um comando.

## Relatar um problema

Abra uma *issue* dizendo o comando usado, a mensagem de erro inteira e a versão
do Python. Nunca envie dados de pacientes.

## Enviar código

1. Para mudanças grandes, abra uma *issue* antes e conte a ideia.
2. Instale e rode os testes:

```
python -m pip install -e . pytest
python -m pytest
```

3. Toda mudança de cálculo precisa de um teste com dados inventados.
4. Se o resultado puder ser mal interpretado, escreva o aviso junto.
