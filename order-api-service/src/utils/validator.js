const validateOrderRequest = (body) => {
  const errors = [];

  if (!body.userId) {
    errors.push('userId is required');
  } else if (typeof body.userId !== 'string') {
    errors.push('userId must be a string');
  } else if (!isValidUUID(body.userId)) {
    errors.push('userId must be a valid UUID');
  }

  if (!body.items) {
    errors.push('items is required');
  } else if (!Array.isArray(body.items)) {
    errors.push('items must be an array');
  } else if (body.items.length === 0) {
    errors.push('items array cannot be empty');
  } else {
    body.items.forEach((item, index) => {
      if (!item.productId) {
        errors.push(`items[${index}].productId is required`);
      } else if (typeof item.productId !== 'string') {
        errors.push(`items[${index}].productId must be a string`);
      }

      if (item.quantity === undefined || item.quantity === null) {
        errors.push(`items[${index}].quantity is required`);
      } else if (typeof item.quantity !== 'number') {
        errors.push(`items[${index}].quantity must be a number`);
      } else if (item.quantity < 1) {
        errors.push(`items[${index}].quantity must be at least 1`);
      } else if (!Number.isInteger(item.quantity)) {
        errors.push(`items[${index}].quantity must be an integer`);
      }

      if (item.price === undefined || item.price === null) {
        errors.push(`items[${index}].price is required`);
      } else if (typeof item.price !== 'number') {
        errors.push(`items[${index}].price must be a number`);
      } else if (item.price <= 0) {
        errors.push(`items[${index}].price must be greater than 0`);
      }
    });
  }

  return {
    isValid: errors.length === 0,
    errors
  };
};

const isValidUUID = (uuid) => {
  const uuidRegex = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
  return uuidRegex.test(uuid);
};

module.exports = {
  validateOrderRequest,
  isValidUUID
};
