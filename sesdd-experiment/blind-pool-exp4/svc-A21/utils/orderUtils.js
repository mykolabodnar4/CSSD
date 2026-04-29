exports.calculateOrderTotal = (items, products) => {
  return items.reduce((total, item) => {
    const product = products.find(p => p._id.toString() === item.productId);
    if (!product) {
      throw new Error(`Product not found: ${item.productId}`);
    }
    return total + (product.price * item.quantity);
  }, 0);
};
