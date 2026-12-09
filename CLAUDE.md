# House rules

These rules apply to every change, written by a person or by an AI agent.

## Running things

- Everything runs in Docker: `docker compose run --rm web python manage.py <command>`.
- Tests: `docker compose run --rm web python manage.py test`.

## Data belongs to one client

- Every queryset a user sees is filtered by the user's client: `self.client`, set by `ClientScopedMixin`.
- Never `Model.objects.all()` in a view. A row of another client answers 404.

## Money

- Money is `Decimal`, never `float`.
- Round to the cent with `ROUND_HALF_UP` (`quantize(Decimal("0.01"), ROUND_HALF_UP)`).

## Where code goes

- Views stay thin: they read the request, call a service or a model method, and render.
- Business rules live in `services.py` or on the model, where tests can reach them.

## Tests

- Every change comes with tests: a fixed bug gets a test that failed before the fix.
- Create test data with the helpers in `rentals/tests/factories.py`.

## Words

Use the same words as the business: client, owner, property, reservation, payout, invoice.
Dates and numbers shown to people go through Django's formats, not hard-coded patterns.
