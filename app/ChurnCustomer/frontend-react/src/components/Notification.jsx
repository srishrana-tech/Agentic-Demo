const Notification = ({ notifications, onRemove }) => {
  if (!notifications.length) return null

  return (
    <div className="fixed top-4 right-4 z-50 space-y-2">
      {notifications.map((notification) => (
        <div
          key={notification.id}
          className={`notification max-w-sm px-4 py-3 rounded-lg shadow-lg cursor-pointer ${
            notification.type === 'success' ? 'bg-green-500 text-white' :
            notification.type === 'error' ? 'bg-red-500 text-white' :
            notification.type === 'warning' ? 'bg-yellow-500 text-black' :
            'bg-blue-500 text-white'
          }`}
          onClick={() => onRemove(notification.id)}
        >
          <p>{notification.message}</p>
        </div>
      ))}
    </div>
  )
}

export default Notification