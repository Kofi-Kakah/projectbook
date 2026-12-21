import { Check, ChevronDown } from 'lucide-react'
import { useEffect, useId, useRef, useState } from 'react'

export interface DropdownOption {
  value: string
  label: string
}

interface DropdownProps {
  id?: string
  value: string
  options: DropdownOption[]
  onChange: (value: string) => void
  ariaLabel: string
  disabled?: boolean
  className?: string
  searchable?: boolean
  footerLabel?: string
  onFooterAction?: () => void
  title?: string
}

export function Dropdown({
  id,
  value,
  options,
  onChange,
  ariaLabel,
  disabled = false,
  className = '',
  searchable = false,
  footerLabel,
  onFooterAction,
  title,
}: DropdownProps) {
  const generatedId = useId()
  const listId = `${id ?? generatedId}-options`
  const rootRef = useRef<HTMLDivElement>(null)
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const visibleOptions = options.filter((option) =>
    option.label.toLocaleLowerCase().includes(query.toLocaleLowerCase()),
  )
  const [activeIndex, setActiveIndex] = useState(() =>
    Math.max(0, options.findIndex((option) => option.value === value)),
  )
  const selected = options.find((option) => option.value === value)

  useEffect(() => {
    if (!open) return
    function closeOnOutsideClick(event: PointerEvent) {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false)
    }
    document.addEventListener('pointerdown', closeOnOutsideClick)
    return () => document.removeEventListener('pointerdown', closeOnOutsideClick)
  }, [open])

  function selectOption(index: number) {
    const option = visibleOptions[index]
    if (!option) return
    onChange(option.value)
    setActiveIndex(index)
    setOpen(false)
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLButtonElement>) {
    if (disabled) return
    if ((event.key === 'ArrowDown' || event.key === 'ArrowUp') && visibleOptions.length) {
      event.preventDefault()
      if (!open) {
        setActiveIndex(Math.max(0, visibleOptions.findIndex((option) => option.value === value)))
        setOpen(true)
      } else {
        const delta = event.key === 'ArrowDown' ? 1 : -1
        setActiveIndex((current) => (current + delta + visibleOptions.length) % visibleOptions.length)
      }
    } else if (event.key === 'Home' && open) {
      event.preventDefault()
      setActiveIndex(0)
    } else if (event.key === 'End' && open) {
      event.preventDefault()
      setActiveIndex(visibleOptions.length - 1)
    } else if ((event.key === 'Enter' || event.key === ' ') && open) {
      event.preventDefault()
      selectOption(activeIndex)
    } else if (event.key === 'Escape' && open) {
      event.preventDefault()
      setOpen(false)
    }
  }

  return (
    <div className={`dropdown${open ? ' is-open' : ''}`} ref={rootRef}>
      <button
        id={id}
        type="button"
        className={`input dropdown-trigger ${className}`}
        role="combobox"
        aria-label={ariaLabel}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listId}
        aria-activedescendant={open ? `${listId}-option-${activeIndex}` : undefined}
        title={title}
        disabled={disabled}
        onClick={() => {
          setQuery('')
          setActiveIndex(Math.max(0, options.findIndex((option) => option.value === value)))
          setOpen((current) => !current)
        }}
        onKeyDown={handleKeyDown}
      >
        <span>{selected?.label ?? 'Choose an option'}</span>
        <ChevronDown size={16} aria-hidden="true" />
      </button>
      {open && <div className="dropdown-menu">
        {searchable && <input
          className="dropdown-search"
          type="search"
          value={query}
          aria-label={`Search ${ariaLabel.toLocaleLowerCase()}`}
          placeholder="Search workspaces"
          onChange={(event) => {
            setQuery(event.target.value)
            setActiveIndex(0)
          }}
          onKeyDown={(event) => {
            if (event.key === 'Escape') {
              setOpen(false)
              rootRef.current?.querySelector<HTMLButtonElement>('button[role="combobox"]')?.focus()
            } else if (event.key === 'ArrowDown' && visibleOptions.length) {
              event.preventDefault()
              rootRef.current?.querySelector<HTMLButtonElement>('button[role="combobox"]')?.focus()
              setActiveIndex(0)
            }
          }}
        />}
        <div className="dropdown-options" id={listId} role="listbox" aria-label={ariaLabel}>
        {visibleOptions.map((option, index) => <button
          id={`${listId}-option-${index}`}
          key={option.value}
          type="button"
          role="option"
          aria-selected={option.value === value}
          className={`dropdown-option${index === activeIndex ? ' is-highlighted' : ''}${option.value === value ? ' is-selected' : ''}`}
          onPointerEnter={() => setActiveIndex(index)}
          onClick={() => selectOption(index)}
        >
          <span>{option.label}</span>
          {option.value === value && <Check size={16} aria-hidden="true" />}
        </button>)}
        {visibleOptions.length === 0 && <p className="dropdown-no-results">No matches</p>}
        </div>
        {footerLabel && onFooterAction && <button
          className="dropdown-footer-action"
          type="button"
          onClick={() => {
            setOpen(false)
            setQuery('')
            onFooterAction()
          }}
        >{footerLabel}</button>}
      </div>}
    </div>
  )
}
