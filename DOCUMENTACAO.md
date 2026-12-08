# Documentação Técnica - Hermanos API

Esta documentação detalha a arquitetura, o modelo de dados e o fluxo de negócio do sistema.

## Modelo de Dados (Migrations)
O banco de dados foi modelado para suportar integridade referencial e auditoria. Principais tabelas:

- **Usuarios:** Contém dados de autenticação. O campo `role` define permissões (`admin` ou `barbeiro`). O campo `percentual_comissao` define a regra de negócio de cada profissional.
- **Atendimentos:** Representa a "Comanda". Possui status (`ABERTO`, `FINALIZADO`, `CANCELADO`).
- **ItensAtendimento:** Tabela polimórfica que armazena tanto serviços quanto produtos vendidos. Possui snapshot do `preco_unitario` no momento da venda.
- **MovimentoEstoque:** Auditoria de todas as entradas e saídas de produtos. Essencial para o relatório de custos.

## Fluxo de Lançamento e Comissão

1.  O barbeiro abre um atendimento (`status: ABERTO`).
2.  Adiciona itens. Se for produto, o sistema verifica o estoque e cria um `MovimentoEstoque` de saída.
3.  Ao finalizar, o sistema:
    *   Muda o status para `FINALIZADO`.
    *   Calcula a comissão **apenas sobre o valor dos serviços** (regra de negócio da barbearia).
    *   Cria um registro na tabela `Comissoes` com o percentual do barbeiro.

## Regras de Segurança e Integridade

- **Limite de 48h para Barbeiros:** Barbeiros só podem fazer lançamentos retroativos de até 48h atrás e o sistema força o horário para 12:00 (meio-dia) para evitar manipulação de fuso horário.
- **Admin Override:** Gerentes podem lançar atendimentos em qualquer data e para qualquer barbeiro.
- **Soft Delete:** Produtos e Serviços nunca são deletados do banco, apenas marcados com `ativo=False`, para não quebrar o histórico de atendimentos passados.

## Testes Automatizados
O projeto conta com uma suíte de testes (`pytest`) cobrindo os fluxos principais:
- Autenticação e criação de usuário.
- Cálculo de comissão (apenas serviços).
- Baixa de estoque e validação de estoque zerado.
- Fechamento de atendimento.